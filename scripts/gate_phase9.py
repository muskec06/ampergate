# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 9 gate: short-circuit and selectivity study end to end.

Impedance and fault-current hand cases, the phase 9 seeds, short-circuit and selectivity tables
deterministic across two report runs; writes evals/phase9_gate.json.
Usage: uv run python scripts/gate_phase9.py [--no-ci-check]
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

from ampergate.calc import calculate  # noqa: E402
from ampergate.calc.shortcircuit import Impedance, ik1min_a, source_impedance  # noqa: E402
from ampergate.evaluate.seeded import evaluate_all  # noqa: E402
from ampergate.layout.tables import build_tables  # noqa: E402
from ampergate.spec import load_spec  # noqa: E402
from ampergate.spec.model import SupplySource  # noqa: E402

EXAMPLE = ROOT / "examples" / "apartment-block.yaml"
PHASE9_RULES = ("AG-SC-001", "AG-SC-002", "AG-SEL-101")
Item = dict[str, object]


def hand_cases() -> list[Item]:
    net, _ = source_impedance(SupplySource(kind="network", ik_ka=10, source="gate"), 400)
    tr, kt = source_impedance(SupplySource(kind="transformer", sn_kva=630, uk_pct=6, pk_w=6500, source="gate"), 400)
    src6, _ = source_impedance(SupplySource(kind="network", ik_ka=6, source="gate"), 400)
    ik1 = ik1min_a(src6, Impedance(r_ohm=7.2 * 0.03, x_ohm=0.08 * 0.03), 400 / math.sqrt(3))
    spec = load_spec(EXAMPLE)
    sc = calculate(spec).short_circuit
    assert sc is not None
    lift = next(p for p in sc.pairs if p.downstream == "lift")
    return [
        {
            "item": "network 10 kA at 400 V: X_Q 24.1275, R_Q 2.41275 mOhm",
            "pass": round(net.x_ohm * 1000, 4) == 24.1275 and round(net.r_ohm * 1000, 5) == 2.41275,
        },
        {
            "item": "transformer 630 kVA, 6 %, 6500 W: K_T 0.963336, R 2.5242, X 14.4608 mOhm",
            "pass": kt is not None
            and round(kt, 6) == 0.963336
            and round(tr.r_ohm * 1000, 4) == 2.5242
            and round(tr.x_ohm * 1000, 4) == 14.4608,
        },
        {
            "item": "example: Ik3max at main 6.0002 kA (6 kA network, R_Q = 0.1 X_Q)",
            "pass": round(sc.ik3max_ka["main"], 4) == 6.0002,
            "detail": f"{sc.ik3max_ka['main']:.4f} kA",
        },
        {"item": "Ik1min, 30 m of 2.5 mm2 on a 6 kA network: 322.906 A", "pass": round(ik1, 3) == 322.906},
        {
            "item": "selectivity pair common 25 A -> lift 16 A: ratio 1.5625",
            "pass": lift.upstream == "common" and lift.ratio == 1.5625,
        },
    ]


def tables_item() -> Item:
    spec = load_spec(EXAMPLE)
    names = [t.name for t in build_tables(spec, calculate(spec))]
    return {
        "item": "short-circuit and selectivity tables built",
        "pass": "short_circuit" in names and "selectivity" in names,
        "detail": ", ".join(names),
    }


def determinism(tmp: Path) -> Item:
    digests: list[str] = []
    for n in (1, 2):
        out = tmp / f"r{n}"
        code, _ = run("report", str(EXAMPLE), "--lang", "tr", "--out", str(out))
        if code != 0:
            return {"item": "report runs", "pass": False, "detail": f"exit {code}"}
        digests.append(hashlib.sha256((out / "report.tr.xlsx").read_bytes()).hexdigest())
    return {"item": "calculation report XLSX identical across two runs", "pass": digests[0] == digests[1]}


def main() -> int:
    started = time.perf_counter()
    items = [*hand_cases(), tables_item()]
    with tempfile.TemporaryDirectory() as tmp:
        items.append(determinism(Path(tmp)))
    listed, found, seeds = evaluate_all(ROOT / "eval" / "seeded", ROOT)
    detected = sum(s.detected for s in seeds)
    fps = sum(len(s.false_positives) for s in seeds)
    new = [s.name for s in seeds if s.expected.split(" ")[0] in PHASE9_RULES]
    items.append(
        {
            "item": "seeded faults incl. breaking capacity, minimum fault and selectivity seeds",
            "pass": detected == len(seeds) and fps == 0 and listed == found and len(new) >= 3,
            "detail": f"{detected}/{len(seeds)} detected, {fps} false positives, {len(new)} phase 9 seeds",
        }
    )
    items.append(
        {
            "item": "supply fault level from a real connection letter",
            "pass": None,
            "detail": "example uses an invented 6 kA; owner to supply a distribution company letter",
        }
    )
    items.append(
        {
            "item": "method and assumptions confirmed (IEC 60909-0, theta_e 160 degC, PE = phase, ratio limit)",
            "pass": None,
            "detail": "all unverified (D-070..D-073)",
        }
    )
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    seconds = round(time.perf_counter() - started, 1)
    passed = all(i["pass"] is not False for i in items)
    result = {"gate": "phase-9", "result": "PASS" if passed else "FAIL", "items": items, "run_time_s": seconds}
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase9_gate.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 9 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
