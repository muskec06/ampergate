# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 3 gate: compensation and earthing end to end.

Runs both examples through check, compensation, earthing and tables in en and tr, twice;
recomputes the hand cases; runs the seeded-fault evaluation; writes evals/phase3_gate.json.
Usage: uv run python scripts/gate_phase3.py [--no-ci-check]
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

from gate_phase0 import ci_state, i18n_equal, run  # noqa: E402
from gate_phase1 import dxf_audit_ok  # noqa: E402

from ampergate.calc.compensation import choose_steps  # noqa: E402
from ampergate.calc.earthing import electrode_resistance  # noqa: E402
from ampergate.evaluate.seeded import evaluate_all  # noqa: E402
from ampergate.rules.profile import load_profile  # noqa: E402
from ampergate.spec.model import Electrode  # noqa: E402

EXAMPLES = (ROOT / "examples" / "apartment-block.yaml", ROOT / "examples" / "apartment-block-tr.yaml")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def one_pass(out: Path) -> tuple[list[dict[str, object]], dict[str, str]]:
    items: list[dict[str, object]] = []

    def item(name: str, ok: bool | None, detail: str = "") -> None:
        items.append({"item": name, "pass": ok, "detail": detail})

    for ex in EXAMPLES:
        tag = ex.stem
        base = out / tag
        code, _ = run("check", str(ex), "--out", str(base / "check"))
        calc = json.loads((base / "check" / "calc.json").read_text(encoding="utf-8"))
        comp, earth = calc.get("compensation"), calc.get("earthing")
        item(f"{tag}: check runs, calc has compensation and earthing", code in (0, 1) and bool(comp) and bool(earth))
        for cmd in ("compensation", "earthing"):
            code, _ = run(cmd, str(ex), "--out", str(base / cmd))
            agd = base / cmd / f"{cmd}.agd.json"
            code2, text = run("describe", str(agd), "--spec", str(ex))
            wanted = ("refs not in spec: none", "inside sheet: yes", "text over box: none")
            item(
                f"{tag}: {cmd} drawing written, describe clean",
                code == 0 and code2 == 0 and all(w in text for w in wanted),
            )
        for lang in ("en", "tr"):
            code, _ = run("tables", str(ex), "--lang", lang, "--out", str(base / f"tables-{lang}"))
            names = {p.name for p in (base / f"tables-{lang}").glob("*.agd.json")}
            ok = code == 0 and "compensation-1.agd.json" in names and "earthing-1.agd.json" in names
            item(f"{tag}: tables {lang} include compensation and earthing", ok)
    files = sorted(p for p in out.rglob("*") if p.is_file())
    dxfs = [p for p in files if p.suffix == ".dxf"]
    bad = [p.name for p in dxfs if not dxf_audit_ok(p)]
    item(f"DXF audit clean ({len(dxfs)} files)", not bad and len(dxfs) > 0, ", ".join(bad))
    return items, {str(p.relative_to(out)): sha(p) for p in files}


def hand_cases() -> list[dict[str, object]]:
    q = 100000 * (0.75 - math.tan(math.acos(0.95)))
    steps = choose_steps(q, [2500, 5000, 10000, 20000], 6)
    rod = electrode_resistance(Electrode(id="r", type="rod", length_m=1.5, diameter_mm=20), 100).resistance_ohm
    found = electrode_resistance(Electrode(id="f", type="foundation", length_m=80, area_m2=400), 100).resistance_ohm
    return [
        {
            "item": "hand case: 100 kW, cos 0.8 -> 0.95 needs 42131.6 var, steps 20+20+2.5 kvar",
            "pass": round(q, 1) == 42131.6 and steps == [20000, 20000, 2500],
            "detail": f"{q:.1f} var, {steps}",
        },
        {
            "item": "hand case: rod 1.5 m, d 20 mm, 100 ohm m -> 60.52 ohm; foundation 400 m2 -> 2.22 ohm",
            "pass": rod is not None and found is not None and round(rod, 2) == 60.52 and round(found, 2) == 2.22,
            "detail": f"{rod}, {found}",
        },
    ]


def main() -> int:
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        items, first = one_pass(Path(a))
        _, second = one_pass(Path(b))
    items.append({"item": f"all {len(first)} outputs identical across two runs", "pass": first == second, "detail": ""})
    items += hand_cases()
    listed, found, seeds = evaluate_all(ROOT / "eval" / "seeded", ROOT)
    detected = sum(s.detected for s in seeds)
    fps = sum(len(s.false_positives) for s in seeds)
    new = [
        s.name
        for s in seeds
        if s.expected.split(" ")[0] in ("AG-COMP-001", "AG-COMP-002", "AG-EARTH-001", "AG-EARTH-003")
    ]
    items.append(
        {
            "item": "seeded faults incl. compensation/earthing: all detected, no false positives",
            "pass": detected == len(seeds) and fps == 0 and listed == found and len(new) >= 4,
            "detail": f"{detected}/{len(seeds)} detected, {fps} false positives, {len(new)} phase 3 seeds",
        }
    )
    verified, total = load_profile("tr-interior").counts()
    items.append(
        {
            "item": "rules verified by the owner (tr-interior)",
            "pass": None,
            "detail": f"{verified}/{total} verified; formulas (compensation, earthing) unverified (D-043)",
        }
    )
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    seconds = round(time.perf_counter() - started, 1)
    passed = all(i["pass"] is not False for i in items)
    result = {
        "gate": "phase-3",
        "result": "PASS" if passed else "FAIL",
        "items": items,
        "output_files": len(first),
        "run_time_s": seconds,
    }
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase3_gate.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 3 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
