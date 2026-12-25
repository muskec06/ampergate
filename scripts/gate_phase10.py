# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 10 gate: generator sizing end to end.

Sizing and motor-start hand cases, the phase 10 seeds, single-line diagram determinism, describe
and DXF audit; writes evals/phase10_gate.json. Usage: uv run python scripts/gate_phase10.py [--no-ci-check]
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

EXAMPLE = ROOT / "examples" / "apartment-block.yaml"
PHASE10_RULES = ("AG-GEN-001", "AG-GEN-002")
Item = dict[str, object]


def hand_cases() -> list[Item]:
    calc = calculate(load_spec(EXAMPLE))
    g = calc.generator
    assert g is not None
    s_common = 10840 / calc.panels["common"].power_factor
    start = (s_common - 1875 + 6 * 1875) / 1000 / 0.95
    return [
        {
            "item": "sizing: common 10 840 W / cos phi / 0.95 = 12.867 kVA, 11.411 kW -> gen-demo-20",
            "pass": round(g.required_kva, 3) == round(s_common / 1000 / 0.95, 3)
            and round(g.required_kw, 3) == 11.411
            and g.chosen == "gen-demo-20",
            "detail": f"{g.required_kva:.3f} kVA, {g.required_kw:.3f} kW, {g.chosen}",
        },
        {
            "item": "motor start: pump 1.875 kVA x 6 -> 22.735 kVA during start <= 30 kVA",
            "pass": g.motor == "common-pump"
            and g.start_load_kva is not None
            and round(g.start_load_kva, 3) == round(start, 3) == 22.735
            and g.set_motor_start_kva == 30,
            "detail": f"{g.start_load_kva:.3f} kVA" if g.start_load_kva else "-",
        },
    ]


def drawing_items(tmp: Path) -> list[Item]:
    digests: list[dict[str, str]] = []
    for n in (1, 2):
        out = tmp / f"run{n}"
        code, _ = run("generator-diagram", str(EXAMPLE), "--out", str(out))
        if code != 0:
            return [{"item": "generator-diagram command", "pass": False, "detail": f"exit {code}"}]
        digests.append({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir())})
    spec = load_spec(EXAMPLE)
    ids = {p.id for p in spec.panels} | {c.id for c in spec.circuits} | {"gen"}
    text = describe(read_agd(tmp / "run1" / "generator-sld.agd.json"), ids)
    wanted = ("refs not in spec: none", "inside sheet: yes", "text over box: none")
    dxfs = sorted((tmp / "run1").glob("*.dxf"))
    return [
        {
            "item": f"single-line diagram: {len(digests[0])} files identical across two runs",
            "pass": digests[0] == digests[1] and len(digests[0]) == 5,
        },
        {"item": "single-line diagram describe clean", "pass": all(w in text for w in wanted)},
        {
            "item": f"single-line diagram DXF audit clean ({len(dxfs)} files)",
            "pass": bool(dxfs) and all(map(dxf_audit_ok, dxfs)),
        },
    ]


def main() -> int:
    started = time.perf_counter()
    items = hand_cases()
    with tempfile.TemporaryDirectory() as tmp:
        items += drawing_items(Path(tmp))
    listed, found, seeds = evaluate_all(ROOT / "eval" / "seeded", ROOT)
    detected = sum(s.detected for s in seeds)
    fps = sum(len(s.false_positives) for s in seeds)
    new = [s.name for s in seeds if s.expected.split(" ")[0] in PHASE10_RULES]
    items.append(
        {
            "item": "seeded faults incl. generator size and motor-start seeds",
            "pass": detected == len(seeds) and fps == 0 and listed == found and len(new) >= 2,
            "detail": f"{detected}/{len(seeds)} detected, {fps} false positives, {len(new)} phase 10 seeds",
        }
    )
    items.append(
        {
            "item": "real generator catalogue, site derating and motor start data",
            "pass": None,
            "detail": "illustrative only (D-065, D-075); owner to supply",
        }
    )
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    seconds = round(time.perf_counter() - started, 1)
    passed = all(i["pass"] is not False for i in items)
    result = {"gate": "phase-10", "result": "PASS" if passed else "FAIL", "items": items, "run_time_s": seconds}
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase10_gate.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 10 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
