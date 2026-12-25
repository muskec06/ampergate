# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.drawing import describe, dump_agd
from ampergate.drawing.describe import item_box
from ampergate.drawing.model import Drawing, Line, SymbolRef, Text
from ampergate.layout.riser import layout_riser
from ampergate.spec import SpecError, load_spec, parse_spec
from ampergate.spec.model import Spec
from tests.drawing_checks import check_no_shared_lines, check_overlaps, check_wires

ROOT = Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "apartment-block.yaml"
OFFICE = ROOT / "examples" / "substation-office.yaml"
GOLDEN = ROOT / "tests" / "golden"


def riser() -> Drawing:
    spec = load_spec(EXAMPLE)
    return layout_riser(spec, calculate(spec))


def hard_case() -> Spec:
    """Main panel on a middle storey, two basements, sub-panels three deep, five panels on a storey."""

    def panel(pid: str, parent: str, level: str | None = None, meter: str = "none") -> dict[str, object]:
        out: dict[str, object] = {"id": pid, "name": f"Panel {pid}", "parent": parent, "declared_power_w": 3000}
        out["feeder"] = {"length_m": 12, "meter": {"kind": meter}}
        return out | ({"level": level} if level is not None else {})

    levels = [{"id": x, "name": x.upper()} for x in ("b2", "b1", "g", "f1", "f2", "f3")]
    panels: list[dict[str, object]] = [{"id": "main", "name": "Main", "level": "g"}]
    panels += [panel(f"a{i}", "main", "f1", "single-phase") for i in range(5)]
    panels += [panel("park", "main", "b1"), panel("pump", "main", "b2"), panel("shop", "main", None, "three-phase")]
    panels += [panel("s1", "shop"), panel("s2", "shop", "f2"), panel("s3", "shop", "f3"), panel("s4", "shop", "b2")]
    panels += [panel("p1", "park", "b2"), panel("p2", "park"), panel("x1", "s2", "f3"), panel("x2", "s2", "f2")]
    return parse_spec(
        {
            "project": {
                "name": "Hard case",
                "profile": "none",
                "power_factor": 0.9,
                "data_pack": "illustrative",
                "defaults": {
                    "cable_type_1ph": "cu-demo-3c",
                    "cable_type_3ph": "cu-demo-5c",
                    "breaker_series": ["mcb-demo-c"],
                    "installation": "demo-b",
                },
            },
            "supply": {"voltage_v": 400, "phases": 3, "system": "TN-S"},
            "building": {"levels": levels},
            "panels": panels,
        }
    )


def cases() -> list[tuple[Spec, Drawing]]:
    out: list[tuple[Spec, Drawing]] = []
    for spec in (load_spec(EXAMPLE), load_spec(OFFICE), hard_case()):
        out.append((spec, layout_riser(spec, calculate(spec))))
    return out


def test_no_overlap_of_symbols_and_texts() -> None:
    for _, d in cases():
        check_overlaps(d)


def test_wires_clear_of_texts_and_foreign_symbols() -> None:
    for _, d in cases():
        check_wires(d)


def test_feeders_never_share_a_line() -> None:
    for spec, d in cases():
        check_no_shared_lines(d, {p.id: p.parent for p in spec.panels})


def test_panels_stand_in_their_storey() -> None:
    spec = hard_case()
    d = layout_riser(spec, calculate(spec))
    assert spec.building is not None
    lines = sorted({i.y1 for i in d.items if isinstance(i, Line) and i.role == "grid"})
    order = [x.id for x in spec.building.levels]
    assert len(lines) == len(order) + 1
    symbols = {i.ref: i.y for i in d.items if isinstance(i, SymbolRef) and i.name == "panel" and i.ref != "sheet"}
    for p in spec.panels:
        assert p.level is not None
        k = order.index(p.level)
        assert lines[k] < symbols[p.id] < lines[k + 1], p.id


def test_level_errors() -> None:
    low: dict[str, object] = {"id": "g", "name": "G", "elevation_m": 0}
    high: dict[str, object] = {"id": "f1", "name": "1", "elevation_m": 3}

    def spec(levels: list[dict[str, object]], **panel: str) -> Spec:
        return parse_spec(
            {
                "project": {"name": "T", "profile": "none", "power_factor": 1.0},
                "supply": {"voltage_v": 400, "phases": 3, "system": "TN-S"},
                "building": {"levels": levels},
                "panels": [{"id": "main", "name": "Main", **panel}],
            }
        )

    assert spec([low, high], level="g").panels[0].level == "g"
    with pytest.raises(SpecError, match="root panel needs a level"):
        spec([low, high])
    with pytest.raises(SpecError, match="no level with id 'x'"):
        spec([low, high], level="x")
    with pytest.raises(SpecError, match="lowest to the highest"):
        spec([high, low], level="g")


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
    # 12 feeder breakers and the incoming one; one of each symbol more in the legend.
    assert "by symbol: breaker 14, earth 2, meter 12, panel 14" in text


def test_every_panel_drawn_once() -> None:
    d = riser()
    panels = sorted(i.ref for i in d.items if isinstance(i, SymbolRef) and i.name == "panel" and i.ref != "sheet")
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
