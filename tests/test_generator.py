# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Generator sizing (phase 10)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.data import load_pack
from ampergate.drawing.model import SymbolRef
from ampergate.i18n.errors import AgError
from ampergate.layout.generator_sld import layout_generator_sld
from ampergate.rules.builtin import run_checks
from ampergate.spec import load_spec
from ampergate.spec.load import parse_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def test_example_generator_section() -> None:
    gen = load_spec(EXAMPLE).generator
    assert gen is not None and gen.panels == ["common"] and gen.derating is not None
    assert not gen.derating.verified


def test_pack_generators() -> None:
    sets = load_pack("illustrative").generator_sets
    assert sorted(s.rated_kva for s in sets.values()) == [20, 33, 66, 110]
    assert all(s.source and not s.verified for s in sets.values())


@pytest.mark.parametrize(
    ("generator", "code"),
    [
        ({"id": "gen", "panels": ["nowhere"]}, "nowhere"),
        ({"id": "gen", "circuits": ["main-x"]}, "main-x"),
        ({"id": "main", "panels": ["common"]}, "main"),
    ],
)
def test_generator_references_checked(generator: dict[str, object], code: str) -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["generator"] = generator
    with pytest.raises(AgError) as err:
        parse_spec(data)
    assert code in str(err.value.lines)


def test_sizing_hand_case() -> None:
    """common: demand 10 840 W at cos phi 0.88682 -> 12 223.4 VA; derating 0.95 -> 12.867 kVA,
    11.411 kW; smallest set covering both: gen-demo-20 (20 kVA, 16 kW)."""
    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    g = calc.generator
    assert g is not None and [x.id for x in g.loads] == ["common"]
    assert g.required_kva == pytest.approx(10840 / calc.panels["common"].power_factor / 1000 / 0.95)
    assert g.required_kw == pytest.approx(10.84 / 0.95)
    assert g.chosen == "gen-demo-20"
    assert "AG-GEN-001" not in {f.rule_id for f in run_checks(spec, calc).findings}


def test_nested_and_circuit_counted_once() -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["generator"]["panels"] = ["common", "lift"]
    data["generator"]["circuits"] = ["common-pump"]
    spec = parse_spec(data)
    g = calculate(spec).generator
    assert g is not None and [x.id for x in g.loads] == ["common"]


def test_active_power_limits_choice() -> None:
    """A load at cos phi 1: 17 kW / 0.95 = 17.9 kVA fits 20 kVA, but 17.9 kW > 16 kW, so gen-demo-33."""
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["panels"][0].setdefault("circuits", []).append(
        {"id": "heat", "kind": "fixed-load", "power_w": 17000, "phase": "L123", "power_factor": 1.0}
    )
    data["generator"] = {"id": "gen", "circuits": ["main-heat"], "derating": data["generator"]["derating"]}
    g = calculate(parse_spec(data)).generator
    assert g is not None and g.chosen == "gen-demo-33"


def test_motor_start_hand_case() -> None:
    """Largest backed motor: common-pump 1500 W / 0.8 = 1.875 kVA. While it starts (multiple 6):
    (12 223.4 - 1 875 + 6 x 1 875) / 1000 / 0.95 = 22.735 kVA <= 30 kVA (gen-demo-20 at 30 % dip)."""
    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    g = calc.generator
    assert g is not None and g.motor == "common-pump"
    total = 10840 / calc.panels["common"].power_factor
    assert g.start_load_kva == pytest.approx((total - 1875 + 6 * 1875) / 1000 / 0.95)
    assert g.set_motor_start_kva == 30 and g.set_dip_pct == 30
    assert "AG-GEN-002" not in {f.rule_id for f in run_checks(spec, calc).findings}


def test_motor_start_skipped_without_multiple() -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    del data["generator"]["motor_start_multiple"]
    spec = parse_spec(data)
    report = run_checks(spec, calculate(spec))
    assert "AG-GEN-002" in {s.rule_id for s in report.skipped}


def test_diagram_golden_and_describe(tmp_path: Path) -> None:
    res = CliRunner().invoke(app, ["generator-diagram", str(EXAMPLE), "--out", str(tmp_path)])
    assert res.exit_code == 0, res.output
    golden = EXAMPLE.parent.parent / "tests" / "golden"
    for name in ("generator-sld.agd.json", "generator-sld.tr.svg"):
        assert (tmp_path / name).read_bytes() == (golden / f"apartment-block.{name}").read_bytes(), name
    res = CliRunner().invoke(app, ["describe", str(tmp_path / "generator-sld.agd.json"), "--spec", str(EXAMPLE)])
    assert "refs not in spec: none" in res.output and "text over box: none" in res.output


def test_diagram_one_box_per_load() -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["generator"]["circuits"] = ["floor1-1-k1"]
    spec = parse_spec(data)
    drawing = layout_generator_sld(spec, calculate(spec))
    assert drawing is not None
    drawn = [(i.ref, i.name) for i in drawing.items if isinstance(i, SymbolRef) and i.ref != "sheet"]
    assert sorted(drawn) == [
        ("common", "panel"),
        ("floor1-1-k1", "load"),
        ("gen", "ats"),
        ("gen", "generator"),
        ("main", "network"),
    ]


def test_diagram_none_without_generator() -> None:
    spec = load_spec(EXAMPLE)
    calc = calculate(spec).model_copy(update={"generator": None})
    assert layout_generator_sld(spec, calc) is None
