# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

from itertools import combinations, pairwise
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.drawing import describe, dump_agd
from ampergate.drawing.describe import Box, item_box
from ampergate.drawing.model import Drawing, Line, Polyline, SymbolRef, Text
from ampergate.layout.riser import layout_riser
from ampergate.spec import SpecError, load_spec, parse_spec
from ampergate.spec.model import Spec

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


def crosses(a: Box, b: Box) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def test_no_overlap_of_symbols_and_texts() -> None:
    for spec, d in cases():
        boxes = [(i, item_box(i, d)) for i in d.items if isinstance(i, SymbolRef | Text)]
        for (ia, a), (ib, b) in combinations(boxes, 2):
            assert not crosses(a, b), (spec.project.name, ia, ib)


def segments(d: Drawing) -> list[tuple[str, Box]]:
    out: list[tuple[str, Box]] = []
    for i in d.items:
        if isinstance(i, Line) and i.role in ("wire", "bus"):
            out.append((i.ref, item_box(i, d)))
        elif isinstance(i, Polyline):
            for (x1, y1), (x2, y2) in pairwise(i.points):
                out.append((i.ref, (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))))
    return out


def test_wires_clear_of_texts_and_foreign_symbols() -> None:
    for spec, d in cases():
        segs = segments(d)
        for i in d.items:
            if not isinstance(i, SymbolRef | Text):
                continue
            x0, y0, x1, y1 = item_box(i, d)
            for ref, (a0, b0, a1, b1) in segs:
                if isinstance(i, SymbolRef) and ref == i.ref:
                    continue
                hit = a0 < x1 - 0.01 and a1 > x0 + 0.01 and b0 < y1 - 0.01 and b1 > y0 + 0.01
                assert not hit, (spec.project.name, ref, i)


def test_feeders_never_share_a_line() -> None:
    """Wires of different panels may cross at a point but never run on top of each other."""
    for spec, d in cases():
        parent = {p.id: p.parent for p in spec.panels}
        for (ra, a), (rb, b) in combinations(segments(d), 2):
            if ra == rb or parent[ra] == rb or parent[rb] == ra:
                continue
            same_h = a[1] == a[3] == b[1] == b[3] and min(a[2], b[2]) - max(a[0], b[0]) > 0.01
            same_v = a[0] == a[2] == b[0] == b[2] and min(a[3], b[3]) - max(a[1], b[1]) > 0.01
            assert not (same_h or same_v), (spec.project.name, ra, rb)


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
