# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Main panel pre-design front view (phase 8 step 04)."""

from __future__ import annotations

from pathlib import Path

import yaml
from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.drawing.model import Rect
from ampergate.layout.main_panel import grid, layout_main_panel
from ampergate.spec import load_spec
from ampergate.spec.load import parse_spec
from tests.drawing_checks import check_inside, check_overlaps, check_wires

ROOT = Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "apartment-block.yaml"
GOLDEN = ROOT / "tests" / "golden"


def test_golden_and_cli(tmp_path: Path) -> None:
    res = CliRunner().invoke(app, ["main-panel", str(EXAMPLE), "--out", str(tmp_path)])
    assert res.exit_code == 0, res.output
    for name in ("main-panel.agd.json", "main-panel.tr.svg"):
        assert (tmp_path / name).read_bytes() == (GOLDEN / f"apartment-block.{name}").read_bytes(), name
    res = CliRunner().invoke(app, ["describe", str(tmp_path / "main-panel.agd.json"), "--spec", str(EXAMPLE)])
    assert "refs not in spec: none" in res.output and "text over box: none" in res.output
    assert "inside sheet: yes" in res.output


def test_outgoing_mccb_row() -> None:
    """A 3-phase child panel of 80 kW gets a breaker from the moulded-case series, so it appears as
    an outgoing device drawn at catalogue size / scale next to the incoming one."""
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
    spec = parse_spec(data)
    calc = calculate(spec)
    assert calc.main_devices is not None
    roles = [(d.element_id, d.role) for d in calc.main_devices.devices]
    assert ("plant", "outgoing") in roles
    drawing = layout_main_panel(spec, calc)
    assert drawing is not None
    plant = next(d for d in calc.main_devices.devices if d.element_id == "plant")
    box = next(i for i in drawing.items if isinstance(i, Rect) and i.ref == "plant")
    assert plant.width_mm is not None
    check_overlaps(drawing)
    check_wires(drawing)
    check_inside(drawing)
    assert round(box.w, 6) == round(plant.width_mm / grid().scale, 6)


def test_no_devices_no_drawing() -> None:
    spec = load_spec(EXAMPLE)
    calc = calculate(spec).model_copy(update={"main_devices": None})
    assert layout_main_panel(spec, calc) is None
