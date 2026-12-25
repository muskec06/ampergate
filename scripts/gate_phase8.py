# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 8 gate: main panel pre-design end to end.

Catalogue section validation; MCCB, busbar and heat-loss hand cases; the outgoing MCCB case;
seeded faults; main-panel drawing determinism, describe and DXF audit; writes
evals/phase8_gate.json. Usage: uv run python scripts/gate_phase8.py [--no-ci-check]
"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

from gate_phase0 import ci_state, i18n_equal, run  # noqa: E402
from gate_phase1 import dxf_audit_ok  # noqa: E402

from ampergate.calc import calculate  # noqa: E402
from ampergate.data import load_pack  # noqa: E402
from ampergate.drawing import describe, read_agd  # noqa: E402
from ampergate.evaluate.seeded import evaluate_all  # noqa: E402
from ampergate.layout.main_panel import layout_main_panel  # noqa: E402
from ampergate.spec import load_spec  # noqa: E402
from ampergate.spec.load import parse_spec  # noqa: E402

EXAMPLE = ROOT / "examples" / "apartment-block.yaml"
PHASE8_RULES = ("AG-MCCB-001", "AG-BUS-001", "AG-HEAT-001")
Item = dict[str, object]


def catalogue() -> list[Item]:
    pack = load_pack("illustrative")
    rows = [*pack.devices.values(), *pack.busbars.values()]
    ok = len(pack.devices) >= 5 and len(pack.busbars) >= 3 and all(r.source and not r.verified for r in rows)
    detail = f"{len(pack.devices)} devices, {len(pack.busbars)} busbars, all with source, all unverified"
    return [{"item": "catalogue section validates (illustrative pack)", "pass": ok, "detail": detail}]


def hand_cases() -> list[Item]:
    calc = calculate(load_spec(EXAMPLE))
    md = calc.main_devices
    assert md is not None
    inc = md.devices[0]
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["panels"].append(
        {
            "id": "plant",
            "name": "Plant room",
            "parent": "main",
            "feeder": {"length_m": 10, "phases": 3, "installation": "demo-b"},
            "declared_power_w": 80000,
        }
    )
    spec2 = parse_spec(data)
    calc2 = calculate(spec2)
    md2 = calc2.main_devices
    outgoing = [d for d in md2.devices if d.role == "outgoing"] if md2 else []
    drawing = layout_main_panel(spec2, calc2)
    return [
        {
            "item": "hand case: incoming 103.83 A -> smallest 3-pole MCCB at or above is 160 A",
            "pass": round(inc.required_a, 2) == 103.83 and inc.device == "mccb-demo-160-3p",
            "detail": f"{inc.required_a:.2f} A -> {inc.device}",
        },
        {
            "item": "hand case: busbar cu-demo-12x5 (150 A); loss 3 x 7.5 x (103.83/160)^2 = 9.476 W",
            "pass": md.busbar == "cu-demo-12x5" and round(md.loss_w, 3) == 9.476,
            "detail": f"{md.busbar}, {md.loss_w:.3f} W",
        },
        {
            "item": "80 kW three-phase child panel gets an outgoing MCCB and is drawn",
            "pass": [d.element_id for d in outgoing] == ["plant"]
            and outgoing[0].device is not None
            and drawing is not None
            and any(getattr(i, "ref", "") == "plant" for i in drawing.items),
            "detail": ", ".join(f"{d.element_id} {d.device}" for d in outgoing),
        },
    ]


def drawing_items(tmp: Path) -> list[Item]:
    digests: list[dict[str, str]] = []
    for n in (1, 2):
        out = tmp / f"run{n}"
        code, _ = run("main-panel", str(EXAMPLE), "--out", str(out))
        if code != 0:
            return [{"item": "main-panel command", "pass": False, "detail": f"exit {code}"}]
        digests.append({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir())})
    spec = load_spec(EXAMPLE)
    ids = {p.id for p in spec.panels} | {c.id for c in spec.circuits}
    text = describe(read_agd(tmp / "run1" / "main-panel.agd.json"), ids)
    wanted = ("refs not in spec: none", "inside sheet: yes", "text over box: none")
    dxfs = sorted((tmp / "run1").glob("*.dxf"))
    return [
        {
            "item": f"main panel drawing: {len(digests[0])} files identical across two runs",
            "pass": digests[0] == digests[1] and len(digests[0]) == 5,
        },
        {"item": "main panel describe clean", "pass": all(w in text for w in wanted)},
        {
            "item": f"main panel DXF audit clean ({len(dxfs)} files)",
            "pass": bool(dxfs) and all(map(dxf_audit_ok, dxfs)),
        },
    ]


def main() -> int:
    started = time.perf_counter()
    items = catalogue() + hand_cases()
    with tempfile.TemporaryDirectory() as tmp:
        items += drawing_items(Path(tmp))
    listed, found, seeds = evaluate_all(ROOT / "eval" / "seeded", ROOT)
    detected = sum(s.detected for s in seeds)
    fps = sum(len(s.false_positives) for s in seeds)
    new = [s.name for s in seeds if s.expected.split(" ")[0] in PHASE8_RULES]
    items.append(
        {
            "item": "seeded faults incl. main panel faults: all detected, no false positives",
            "pass": detected == len(seeds) and fps == 0 and listed == found and len(new) >= 2,
            "detail": f"{detected}/{len(seeds)} detected, {fps} false positives, {len(new)} phase 8 seeds",
        }
    )
    items.append(
        {
            "item": "vendor catalogue data from a licensed source",
            "pass": None,
            "detail": "illustrative only; real catalogues go into private packs (D-065); owner decides vendors",
        }
    )
    items.append(
        {
            "item": "heat-loss method and enclosure dissipation reference",
            "pass": None,
            "detail": "Joule scaling, unverified (D-067); owner to name the reference",
        }
    )
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    seconds = round(time.perf_counter() - started, 1)
    passed = all(i["pass"] is not False for i in items)
    result = {"gate": "phase-8", "result": "PASS" if passed else "FAIL", "items": items, "run_time_s": seconds}
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase8_gate.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 8 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
