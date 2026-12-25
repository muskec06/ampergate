# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Generator sizing (phase 10)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from ampergate.calc import calculate
from ampergate.data import load_pack
from ampergate.i18n.errors import AgError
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
