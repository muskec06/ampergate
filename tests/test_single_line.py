# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Single-line diagrams with device symbols (phase 15 step 04b, D-103)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, get_args

import pytest
import yaml

from ampergate.calc import calculate
from ampergate.calc.load import CalcResult
from ampergate.drawing.io import symbol_library
from ampergate.drawing.model import Drawing, SymbolRef
from ampergate.layout.compensation import layout_compensation
from ampergate.layout.earthing import layout_earthing
from ampergate.layout.generator_sld import layout_generator_sld
from ampergate.layout.substation_sld import layout_substation_sld
from ampergate.spec import load_spec, parse_spec
from ampergate.spec.model import ElectrodeType, Spec
from tests.drawing_checks import check_inside, check_overlaps, check_wires

EXAMPLES = Path(__file__).parent.parent / "examples"
Layout = Callable[[Spec, CalcResult], Drawing | None]


def raw(name: str) -> dict[str, Any]:
    return yaml.safe_load((EXAMPLES / f"{name}.yaml").read_text(encoding="utf-8"))


def clean(spec: Spec, calc: CalcResult, layout: Layout) -> Drawing:
    d = layout(spec, calc)
    assert d is not None
    check_overlaps(d)
    check_wires(d)
    check_inside(d)
    return d


@pytest.mark.parametrize(
    ("name", "layout"),
    [
        ("apartment-block", layout_compensation),
        ("apartment-block", layout_earthing),
        ("apartment-block", layout_generator_sld),
        ("substation-office", layout_substation_sld),
    ],
)
def test_examples_are_clean(name: str, layout: Layout) -> None:
    spec = load_spec(EXAMPLES / f"{name}.yaml")
    clean(spec, calculate(spec), layout)


@pytest.mark.parametrize("count", [0, 1, 2, 12])
def test_compensation_steps(count: int) -> None:
    spec = load_spec(EXAMPLES / "apartment-block.yaml")
    calc = calculate(spec)
    assert calc.compensation is not None
    comp = calc.compensation.model_copy(update={"steps_var": [12500.0] * count})
    d = clean(spec, calc.model_copy(update={"compensation": comp}), layout_compensation)
    capacitors = [i for i in d.items if isinstance(i, SymbolRef) and i.name == "capacitor" and i.ref != "sheet"]
    assert len(capacitors) == count


def test_every_electrode_type() -> None:
    data = raw("apartment-block")
    del data["lightning"]
    data["earthing"]["electrodes"] = [
        {"id": "e1", "type": "rod", "length_m": 1.5, "diameter_mm": 20},
        {"id": "e2", "type": "strip", "length_m": 30, "thickness_mm": 3, "depth_m": 0.6},
        {"id": "e3", "type": "plate", "length_m": 1, "width_m": 0.5, "depth_m": 1},
        {"id": "e4", "type": "ring", "length_m": 60, "diameter_mm": 10, "depth_m": 0.6},
        {"id": "e5", "type": "foundation", "length_m": 80, "depth_m": 0.8, "area_m2": 400},
    ]
    spec = parse_spec(data)
    clean(spec, calculate(spec), layout_earthing)
    assert {f"earth-{t}" for t in get_args(ElectrodeType)} <= set(symbol_library())


def test_many_backed_loads_and_circuits() -> None:
    data = raw("apartment-block")
    data["generator"]["circuits"] = ["floor1-1-k1", "floor2-1-k1", "floor3-1-k1", "floor4-2-k1"]
    spec = parse_spec(data)
    clean(spec, calculate(spec), layout_generator_sld)


def test_cells_of_every_kind_and_long_names() -> None:
    data = raw("substation-office")
    long = "Transformer protection cell with a rather long label"
    data["substation"]["mv_cells"] = [
        {"id": "c1", "kind": "incoming", "label": "Incoming 1", "rated_a": 630},
        {"id": "c2", "kind": "coupling", "label": "Coupling"},
        {"id": "c3", "kind": "metering", "label": "Metering"},
        {"id": "c4", "kind": "transformer", "label": long, "rated_a": 200},
        {"id": "c5", "kind": "protection", "label": "Spare protection", "rated_a": 200},
    ]
    spec = parse_spec(data)
    clean(spec, calculate(spec), layout_substation_sld)
