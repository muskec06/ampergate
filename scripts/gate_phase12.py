# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 12 gate: MV/LV substation single-line end to end.

Transformer loading hand case, the phase 12 seed, single-line drawing deterministic across two runs,
describe and DXF audit; writes evals/phase12_gate.json.
Usage: uv run python scripts/gate_phase12.py [--no-ci-check]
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

EXAMPLE = ROOT / "examples" / "substation-office.yaml"
Item = dict[str, object]


def hand_cases() -> list[Item]:
    tr = calculate(load_spec(EXAMPLE)).transformer
    if tr is None:
        return [{"item": "transformer result", "pass": False}]
    return [
        {
            "item": "loading: S = 35.98 kW / 0.8858 = 40.62 kVA; 160 kVA -> 25.39 %",
            "pass": abs(tr.demand_kva - 40.618) < 1e-3 and abs(tr.loading_pct - 25.386) < 1e-3,
        },
        {"item": "LV rated current: 160 kVA / (sqrt3 x 400 V) = 230.94 A", "pass": abs(tr.in_lv_a - 230.940) < 1e-3},
    ]


def drawing_items(tmp: Path) -> list[Item]:
    digests: list[dict[str, str]] = []
    for n in (1, 2):
        out = tmp / f"run{n}"
        code, _ = run("substation-diagram", str(EXAMPLE), "--out", str(out))
        if code != 0:
            return [{"item": "substation-diagram command", "pass": False, "detail": f"exit {code}"}]
        digests.append({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir())})
    spec = load_spec(EXAMPLE)
    assert spec.substation is not None
    sub = spec.substation
    ids = {p.id for p in spec.panels} | {c.id for c in spec.circuits}
    ids |= {sub.id, sub.transformer.id, *(c.id for c in sub.mv_cells)}
    wanted = ("refs not in spec: none", "inside sheet: yes", "text over box: none")
    text = describe(read_agd(tmp / "run1" / "substation-sld.agd.json"), ids)
    dxfs = sorted((tmp / "run1").glob("*.dxf"))
    return [
        {
            "item": f"single-line: {len(digests[0])} files identical across two runs",
            "pass": digests[0] == digests[1] and len(digests[0]) == 5,
        },
        {"item": "single-line describe clean", "pass": all(w in text for w in wanted)},
        {
            "item": f"single-line DXF audit clean ({len(dxfs)} files)",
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
    new = [s.name for s in seeds if s.expected.startswith("AG-TR-")]
    items.append(
        {
            "item": "seeded faults incl. the transformer seed",
            "pass": detected == len(seeds) and fps == 0 and listed == found and len(new) >= 1,
            "detail": f"{detected}/{len(seeds)} detected, {fps} false positives, {len(new)} phase 12 seeds",
        }
    )
    items.append(
        {
            "item": "MV equipment and transformer loading limits (cited source)",
            "pass": None,
            "detail": "MV cells not checked; loading limit illustrative only; owner to supply sources (D-083)",
        }
    )
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    seconds = round(time.perf_counter() - started, 1)
    passed = all(i["pass"] is not False for i in items)
    result = {"gate": "phase-12", "result": "PASS" if passed else "FAIL", "items": items, "run_time_s": seconds}
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase12_gate.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 12 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
