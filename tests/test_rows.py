# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Row layout rules: order of groups, feeder pairs kept, phase sort, spare fill, overflow."""

from __future__ import annotations

from pathlib import Path

from ampergate.calc import calculate
from ampergate.calc.modules import ModuleDevice
from ampergate.data import load_pack
from ampergate.layout.rows import layout_rows, place_units
from ampergate.rules.builtin import run_checks
from ampergate.spec import load_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def _d(eid: str, n: int, kind: str = "breaker") -> ModuleDevice:
    return ModuleDevice(element_id=eid, kind=kind, poles=None if kind == "meter" else 1, modules=n)  # type: ignore[arg-type]


def test_place_units_keeps_pairs_and_fills_spare() -> None:
    units = [[_d("m1", 4, "meter"), _d("a", 1)], [_d("m2", 4, "meter"), _d("b", 1)], [_d("c", 3)]]
    rows = place_units(units, 6, 2, "p")
    assert [[(s.element_id, s.start) for s in row] for row in rows] == [
        [("m1", 0), ("a", 4), ("p", 5)],
        [("m2", 0), ("b", 4), ("p", 5)],
        [("c", 0)],
    ]


def test_place_units_wide_unit_and_new_spare_rows() -> None:
    rows = place_units([[_d("m", 4, "meter"), _d("x", 3)]], 5, 6, "p")
    assert [[(s.element_id, s.start, s.modules) for s in row] for row in rows] == [
        [("m", 0, 4), ("p", 4, 1)],
        [("x", 0, 3), ("p", 3, 2)],
        [("p", 0, 3)],
    ]


def test_example_rows() -> None:
    spec = load_spec(EXAMPLE)
    rows = layout_rows(spec, calculate(spec), load_pack("illustrative"))
    main = rows["main"]
    assert not main.overflow and len(main.rows) == 4
    assert [s.kind for s in main.rows[0][:2]] == ["meter", "breaker"]
    assert main.rows[3][-1].kind == "spare"
    common = [s.element_id for s in rows["common"].rows[0]]
    # child feeder (lift panel) first, then 3-phase circuits, single-phase by phase, spare circuit last
    assert common == ["lift", "common-pump", "common-l1", "common-s1", "common-l2", "common-sp1", "common"]


def test_overflow_finding() -> None:
    spec = load_spec(EXAMPLE)
    panels = [p.model_copy(update={"enclosure": "enc-3x12-demo"}) if p.id == "main" else p for p in spec.panels]
    spec = spec.model_copy(update={"panels": panels})
    found = {(f.rule_id, f.element_id) for f in run_checks(spec, calculate(spec)).findings}
    # 36 places for 60 device modules: AG-ENC-002; AG-ROW-001 is not repeated for the same panel
    assert ("AG-ENC-002", "main") in found and ("AG-ROW-001", "main") not in found


def test_overflow_reported_when_module_count_fits() -> None:
    """36 modules fit the 3 x 12 enclosure by count, but units of 7 leave 5 places unused per row."""
    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    assert calc.modules is not None
    main = calc.modules.panels["main"]
    circuits = [c.id for p in spec.panels for c in p.circuits][:5]
    main = main.model_copy(
        update={
            "enclosure": "enc-3x12-demo",
            "capacity": 36,
            "modules": 35,
            "total_modules": 35,
            "spare_modules": 0,
            "devices": [_d(c, 7) for c in circuits],
        }
    )
    modules = calc.modules.model_copy(update={"panels": {**calc.modules.panels, "main": main}})
    found = run_checks(spec, calc.model_copy(update={"modules": modules})).findings
    assert [(f.element_id, f.value, f.limit) for f in found if f.rule_id == "AG-ROW-001"] == [("main", 5, 3)]


def test_front_view_golden_and_cli(tmp_path: Path) -> None:
    import io

    import ezdxf
    from typer.testing import CliRunner

    from ampergate.cli import app

    golden = Path(__file__).parent / "golden"
    result = CliRunner().invoke(app, ["panels", str(EXAMPLE), "--out", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert len(list(tmp_path.glob("panel-*.agd.json"))) == len(load_spec(EXAMPLE).panels)
    for name in ("panel-main.agd.json", "panel-main.en.svg", "panel-common.tr.svg"):
        assert (tmp_path / name).read_bytes() == (golden / f"apartment-block.{name}").read_bytes()
    doc = ezdxf.read(io.StringIO((tmp_path / "panel-main.en.dxf").read_text(encoding="utf-8")))  # pyright: ignore
    assert not doc.audit().has_errors
    result = CliRunner().invoke(app, ["describe", str(tmp_path / "panel-main.agd.json"), "--spec", str(EXAMPLE)])
    assert "refs not in spec: none" in result.output and "text over box: none" in result.output


def test_equal_panels_share_a_type() -> None:
    from ampergate.drawing.model import Table
    from ampergate.layout.panel_front import layout_panels, panel_types
    from tests.drawing_checks import check_inside, check_overlaps

    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    pack = load_pack("illustrative")
    layouts = layout_rows(spec, calc, pack)
    types = panel_types(spec, calc, layouts)
    flats = [p.id for p in spec.panels if p.id.startswith("floor")]
    assert types == [["main"], flats, ["common"], ["lift"]]
    for same in types:
        d = layout_panels(spec, calc, pack, layouts, [same])
        check_overlaps(d)
        check_inside(d)
        tables = [i for i in d.items if isinstance(i, Table)]
        assert len(tables) == (2 if len(same) > 1 else 1)
    d = layout_panels(spec, calc, pack, layouts, [flats])
    listed = [i for i in d.items if isinstance(i, Table)][1]
    assert sorted(c.literal or "" for row in listed.rows for c in (row[0], row[2])) == sorted(flats)


def test_small_panels_share_a_sheet() -> None:
    from ampergate.layout.panel_front import layout_panels, panel_groups
    from tests.drawing_checks import check_inside, check_overlaps

    spec = load_spec(EXAMPLE.parent / "substation-office.yaml")
    calc = calculate(spec)
    pack = load_pack("illustrative")
    layouts = layout_rows(spec, calc, pack)
    groups = panel_groups(spec, calc, pack, layouts)
    assert groups == [[["main"], ["f1", "f2"]]]  # the plant room panel has no devices to show
    d = layout_panels(spec, calc, pack, layouts, groups[0])
    check_overlaps(d)
    check_inside(d)


def test_another_cable_makes_another_type() -> None:
    from ampergate.layout.panel_front import panel_types

    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    assert calc.selection is not None
    layouts = layout_rows(spec, calc, load_pack("illustrative"))
    items = dict(calc.selection.items)
    items["floor3-1-l1"] = items["floor3-1-l1"].model_copy(update={"cable": None})
    changed = calc.model_copy(update={"selection": calc.selection.model_copy(update={"items": items})})
    assert ["floor3-1"] in panel_types(spec, changed, layouts)
