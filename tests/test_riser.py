# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

from itertools import combinations
from pathlib import Path

from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.drawing import describe, dump_agd
from ampergate.drawing.describe import item_box
from ampergate.drawing.model import Drawing, SymbolRef, Text
from ampergate.layout.riser import layout_riser
from ampergate.spec import load_spec, parse_spec

ROOT = Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "apartment-block.yaml"
GOLDEN = ROOT / "tests" / "golden"


def riser() -> Drawing:
    spec = load_spec(EXAMPLE)
    return layout_riser(spec, calculate(spec))


def test_no_overlap_between_refs() -> None:
    d = riser()
    boxes = [(i.ref, item_box(i, d)) for i in d.items if i.role not in ("wire", "frame")]
    for (ra, a), (rb, b) in combinations(boxes, 2):
        if ra == rb:
            continue
        overlap = a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
        assert not overlap, (ra, a, rb, b)


def test_meter_clear_of_labels() -> None:
    d = riser()
    for m in (i for i in d.items if isinstance(i, SymbolRef) and i.name == "meter"):
        mb = item_box(m, d)
        for t in (i for i in d.items if isinstance(i, Text) and i.ref == m.ref):
            tb = item_box(t, d)
            assert not (mb[0] < tb[2] and tb[0] < mb[2] and mb[1] < tb[3] and tb[1] < mb[3]), m.ref


def test_inside_sheet_and_refs() -> None:
    spec = load_spec(EXAMPLE)
    text = describe(riser(), {p.id for p in spec.panels})
    assert "inside sheet: yes" in text
    assert "refs not in spec: none" in text
    assert "text over box: none" in text
    assert "by symbol: breaker 12, meter 11, panel 13" in text


def test_every_panel_drawn_once() -> None:
    d = riser()
    panels = sorted(i.ref for i in d.items if isinstance(i, SymbolRef) and i.name == "panel")
    assert panels == sorted(p.id for p in load_spec(EXAMPLE).panels)


def test_minimal_spec_without_pack() -> None:
    spec = parse_spec(
        {
            "project": {"name": "T", "profile": "none", "power_factor": 1.0},
            "supply": {"voltage_v": 400, "phases": 3, "system": "TN-S"},
            "panels": [
                {"id": "main", "name": "Main"},
                {"id": "a", "name": "A", "parent": "main", "feeder": {"length_m": 5}, "declared_power_w": 1000},
            ],
        }
    )
    d = layout_riser(spec, calculate(spec))
    assert "inside sheet: yes" in describe(d)
    assert any(isinstance(i, Text) and i.content.key == "riser.length" for i in d.items)


def test_golden_and_cli(tmp_path: Path) -> None:
    assert dump_agd(riser()) == (GOLDEN / "apartment-block.riser.agd.json").read_text(encoding="utf-8")
    result = CliRunner().invoke(app, ["riser", str(EXAMPLE), "--out", str(tmp_path)])
    assert result.exit_code == 0, result.output
    for name in ("riser.agd.json", "riser.en.svg", "riser.tr.svg"):
        assert (tmp_path / name).read_bytes() == (GOLDEN / f"apartment-block.{name}").read_bytes(), name
