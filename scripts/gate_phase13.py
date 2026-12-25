# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 13 gate: plumbing risers end to end.

Expansion and units hand cases, the phase 13 seed, riser drawings deterministic across two runs,
describe and DXF audit; writes evals/phase13_gate.json.
Usage: uv run python scripts/gate_phase13.py [--no-ci-check]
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
Item = dict[str, object]


def hand_cases() -> list[Item]:
    spec = load_spec(EXAMPLE)
    risers = {r.id: r for r in calculate(spec).plumbing}
    cw = {s.panel: s for s in risers["cw"].segments}
    dr = {s.panel: s for s in risers["dr"].segments}
    return [
        {
            "item": "expansion: cold water 10 flats + common = 11 spaces, drainage 10",
            "pass": len(spec.plumbing[0].fixtures) == 11 and len(spec.plumbing[1].fixtures) == 10,
        },
        {
            "item": "units: flat 1+2+2+1+2 = 8 -> DN 20; main 10 x 8 + 1 = 81 -> DN 40 (illustrative pack)",
            "pass": cw["floor1-1"].units == 8
            and cw["floor1-1"].dn == 20
            and cw["main"].units == 81
            and cw["main"].dn == 40,
        },
        {
            "item": "drainage: flat 6 -> DN 70; main 60 -> DN 100 (illustrative pack)",
            "pass": dr["floor1-1"].dn == 70 and dr["main"].units == 60 and dr["main"].dn == 100,
        },
    ]


def drawing_items(tmp: Path) -> list[Item]:
    digests: list[dict[str, str]] = []
    for n in (1, 2):
        out = tmp / f"run{n}"
        code, _ = run("plumbing", str(EXAMPLE), "--out", str(out))
        if code != 0:
            return [{"item": "plumbing command", "pass": False, "detail": f"exit {code}"}]
        digests.append({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir())})
    spec = load_spec(EXAMPLE)
    ids = {p.id for p in spec.panels} | {c.id for c in spec.circuits}
    wanted = ("refs not in spec: none", "inside sheet: yes", "text over box: none")
    clean = all(
        all(w in describe(read_agd(tmp / "run1" / f"pl-{s}.agd.json"), ids) for w in wanted) for s in ("cw", "dr")
    )
    dxfs = sorted((tmp / "run1").glob("*.dxf"))
    return [
        {
            "item": f"riser drawings: {len(digests[0])} files identical across two runs",
            "pass": digests[0] == digests[1] and len(digests[0]) == 10,
        },
        {"item": "riser drawings describe clean (cw, dr)", "pass": clean},
        {
            "item": f"riser DXF audit clean ({len(dxfs)} files)",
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
    new = [s.name for s in seeds if s.expected.startswith("AG-PL-")]
    items.append(
        {
            "item": "seeded faults incl. the plumbing seed",
            "pass": detected == len(seeds) and fps == 0 and listed == found and len(new) >= 1,
            "detail": f"{detected}/{len(seeds)} detected, {fps} false positives, {len(new)} phase 13 seeds",
        }
    )
    items.append(
        {
            "item": "fixture units and pipe steps from a cited source (TS EN 806-3 / EN 12056-2 pack)",
            "pass": None,
            "detail": "illustrative invented pack only; owner to supply a licensed pack (D-087)",
        }
    )
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    seconds = round(time.perf_counter() - started, 1)
    passed = all(i["pass"] is not False for i in items)
    result = {"gate": "phase-13", "result": "PASS" if passed else "FAIL", "items": items, "run_time_s": seconds}
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase13_gate.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 13 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
