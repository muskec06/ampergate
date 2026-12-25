# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Main-panel device selection from the catalogue section (phase 8 step 02)."""

from __future__ import annotations

from pathlib import Path

from ampergate.calc import calculate
from ampergate.calc.maindevices import choose_device
from ampergate.data import load_pack
from ampergate.layout.tables import build_tables
from ampergate.rules.builtin import run_checks
from ampergate.spec import load_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def test_choose_device() -> None:
    devices = load_pack("illustrative").devices
    assert choose_device(devices, 100.0, 3) == ("mccb-demo-100-3p", 630.0)
    assert choose_device(devices, 100.1, 3) == ("mccb-demo-160-3p", 630.0)
    assert choose_device(devices, 700.0, 3) == (None, 630.0)
    assert choose_device(devices, 10.0, 1) == (None, None)  # no single-pole MCCB in the pack


def test_example_main_incoming() -> None:
    """Hand case: main panel L1 current 103.83 A (largest phase, demand factor 0.6 applied in the
    load calculation); the illustrative 3-pole MCCBs are 100, 160, 250, 400, 630 A, so the smallest
    at or above 103.83 A is 160 A (105 x 160 x 85 mm, 7.5 W per pole -> 22.5 W)."""
    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    md = calc.main_devices
    assert md is not None and md.panel == "main"
    [inc] = md.devices
    assert inc.role == "incoming" and round(inc.required_a, 2) == 103.83
    assert (inc.device, inc.rated_a, inc.width_mm, inc.height_mm, inc.depth_mm) == (
        "mccb-demo-160-3p",
        160,
        105,
        160,
        85,
    )
    table = next(t for t in build_tables(spec, calc) if t.name == "main_devices")
    assert table.rows[0]["size"] == "105 x 160 x 85"
    assert table.rows[1]["device"] == "cu-demo-12x5"
    assert not [f for f in run_checks(spec, calc).findings if f.rule_id == "AG-MCCB-001"]


def test_busbar_and_heat_loss() -> None:
    """Hand case: incoming load 103.834 A on a 160 A device with 7.5 W per pole:
    P = 3 x 7.5 x (103.834 / 160)^2 = 22.5 x 0.42115 = 9.476 W (Joule scaling, unverified source).
    Busbar: smallest illustrative bar at or above 103.83 A is cu-demo-12x5 (150 A, 60 mm2).
    Main enclosure enc-4x18-demo dissipates 60 W (invented), so no AG-HEAT-001."""
    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    md = calc.main_devices
    assert md is not None
    assert round(md.loss_w, 3) == 9.476
    assert (md.busbar, md.busbar_rated_a, md.busbar_mm2) == ("cu-demo-12x5", 150, 60)
    assert (md.enclosure, md.max_dissipation_w) == ("enc-4x18-demo", 60)
    ids = {f.rule_id for f in run_checks(spec, calc).findings}
    assert not ids & {"AG-BUS-001", "AG-HEAT-001"}
