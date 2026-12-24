# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 5 gate: modular panel output end to end.

Runs both examples through panels and tables in en and tr, twice; checks the front views with
describe; recomputes the hand cases; runs the seeded-fault evaluation; writes
evals/phase5_gate.json. Usage: uv run python scripts/gate_phase5.py [--no-ci-check]
"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

from gate_phase0 import ci_state, i18n_equal, run  # noqa: E402
from gate_phase1 import dxf_audit_ok  # noqa: E402

from ampergate.calc import calculate  # noqa: E402
from ampergate.drawing import describe, read_agd  # noqa: E402
from ampergate.evaluate.seeded import evaluate_all  # noqa: E402
from ampergate.spec import load_spec  # noqa: E402

EXAMPLES = (ROOT / "examples" / "apartment-block.yaml", ROOT / "examples" / "apartment-block-tr.yaml")
PHASE5_RULES = ("AG-ENC-001", "AG-ENC-002", "AG-ENC-003", "AG-ROW-001")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def one_pass(out: Path, check: bool = True) -> tuple[list[dict[str, object]], dict[str, str]]:
    items: list[dict[str, object]] = []

    def item(name: str, ok: bool | None, detail: str = "") -> None:
        items.append({"item": name, "pass": ok, "detail": detail})

    for ex in EXAMPLES:
        tag = ex.stem
        base = out / tag
        spec = load_spec(ex)
        n_panels = len(spec.panels)
        ids = {p.id for p in spec.panels} | {c.id for c in spec.circuits}
        code, _ = run("panels", str(ex), "--out", str(base / "panels"))
        agds = sorted((base / "panels").glob("panel-*.agd.json"))
        wanted = ("refs not in spec: none", "inside sheet: yes", "text over box: none")
        bad: list[str] = []
        for agd in agds if check else []:
            text = describe(read_agd(agd), ids)
            if not all(w in text for w in wanted):
                bad.append(agd.name)
        ok = code == 0 and len(agds) == n_panels and not bad
        item(f"{tag}: one front view per panel ({n_panels}), describe clean", ok, ", ".join(bad))
        for lang in ("en", "tr"):
            code, _ = run("tables", str(ex), "--lang", lang, "--out", str(base / f"tables-{lang}"))
            names = {p.name for p in (base / f"tables-{lang}").glob("*.agd.json")}
            need = {"panel-modules-1.agd.json", "bom-1.agd.json", "labels-1.agd.json"}
            item(f"{tag}: tables {lang} include modules, BOM and labels", code == 0 and need <= names)
    files = sorted(p for p in out.rglob("*") if p.is_file())
    dxfs = [p for p in files if p.suffix == ".dxf"] if check else []
    bad_dxf = [p.name for p in dxfs if not dxf_audit_ok(p)]
    if check:
        item(f"DXF audit clean ({len(dxfs)} files)", not bad_dxf and len(dxfs) > 0, ", ".join(bad_dxf))
    return items, {str(p.relative_to(out)): sha(p) for p in files}


def hand_cases() -> list[dict[str, object]]:
    calc = calculate(load_spec(EXAMPLES[0]))
    assert calc.modules is not None
    flat = calc.modules.panels["floor1-1"]
    main = calc.modules.panels["main"]
    return [
        {
            "item": "hand case: flat panel 7 x 1P = 7 modules, 20 % spare -> 2, enclosure 1 x 12",
            "pass": (flat.modules, flat.spare_modules, flat.enclosure) == (7, 2, "enc-1x12-demo"),
            "detail": f"{flat.modules}, {flat.spare_modules}, {flat.enclosure}",
        },
        {
            "item": "hand case: main panel 10 x (meter 4 + 1P) + meter 7 + 3P 3 = 60, spare 12, enclosure 4 x 18",
            "pass": (main.modules, main.spare_modules, main.enclosure) == (60, 12, "enc-4x18-demo"),
            "detail": f"{main.modules}, {main.spare_modules}, {main.enclosure}",
        },
    ]


def main() -> int:
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        items, first = one_pass(Path(a))
        _, second = one_pass(Path(b), check=False)
    items.append({"item": f"all {len(first)} outputs identical across two runs", "pass": first == second, "detail": ""})
    items += hand_cases()
    listed, found, seeds = evaluate_all(ROOT / "eval" / "seeded", ROOT)
    detected = sum(s.detected for s in seeds)
    fps = sum(len(s.false_positives) for s in seeds)
    new = [s.name for s in seeds if s.expected.split(" ")[0] in PHASE5_RULES]
    items.append(
        {
            "item": "seeded faults incl. enclosure faults: all detected, no false positives",
            "pass": detected == len(seeds) and fps == 0 and listed == found and len(new) >= 2,
            "detail": f"{detected}/{len(seeds)} detected, {fps} false positives, {len(new)} phase 5 seeds",
        }
    )
    items.append(
        {
            "item": "catalogue data (module widths, enclosures) from a licensed source",
            "pass": None,
            "detail": "illustrative pack only; owner to supply catalogue data and spare-ratio source",
        }
    )
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    seconds = round(time.perf_counter() - started, 1)
    passed = all(i["pass"] is not False for i in items)
    result = {
        "gate": "phase-5",
        "result": "PASS" if passed else "FAIL",
        "items": items,
        "output_files": len(first),
        "run_time_s": seconds,
    }
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase5_gate.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 5 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
