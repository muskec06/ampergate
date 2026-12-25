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
    assert table.rows[0]["loss_w"] == 22.5 and table.rows[0]["size"] == "105 x 160 x 85"
    assert not [f for f in run_checks(spec, calc).findings if f.rule_id == "AG-MCCB-001"]
