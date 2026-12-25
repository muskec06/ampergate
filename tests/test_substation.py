# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""MV/LV substation (phase 12)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from ampergate.i18n.errors import AgError
from ampergate.spec import load_spec
from ampergate.spec.load import parse_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "substation-office.yaml"


def test_example_validates() -> None:
    spec = load_spec(EXAMPLE)
    assert spec.substation is not None and spec.substation.transformer.id == "tr1"
    assert [c.kind for c in spec.substation.mv_cells] == ["incoming", "metering", "transformer"]


def test_needs_transformer_source() -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["supply"]["source"] = {"kind": "network", "ik_ka": 10, "source": "t"}
    with pytest.raises(AgError) as err:
        parse_spec(data)
    assert "substation" in str(err.value.lines)


@pytest.mark.parametrize("cells", [[], [{"id": "a", "kind": "transformer", "label": "x"}] * 2])
def test_one_transformer_cell(cells: list[dict[str, str]]) -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["substation"]["mv_cells"] = cells
    with pytest.raises(AgError):
        parse_spec(data)


def test_duplicate_ids() -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["substation"]["transformer"]["id"] = "main"
    with pytest.raises(AgError) as err:
        parse_spec(data)
    assert "main" in str(err.value.lines)


def test_transformer_loading_hand_case() -> None:
    """Root demand 35.98 kW at cos phi 0.8858 -> S 40.62 kVA; 160 kVA -> 25.39 %; I_n 160e3/(sqrt3 400) = 230.94 A."""
    from ampergate.calc import calculate
    from ampergate.rules.builtin import run_checks

    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    tr = calc.transformer
    assert tr is not None
    assert tr.demand_kva == pytest.approx(40.618, abs=1e-3)
    assert tr.loading_pct == pytest.approx(25.386, abs=1e-3)
    assert tr.in_lv_a == pytest.approx(230.940, abs=1e-3)
    ids = {(f.rule_id, f.element_id) for f in run_checks(spec, calc).findings}
    assert ("AG-TR-002", "tr1") in ids and ("AG-TR-001", "tr1") not in ids


def test_no_substation_no_transformer() -> None:
    from ampergate.calc import calculate

    apartment = EXAMPLE.parent / "apartment-block.yaml"
    assert calculate(load_spec(apartment)).transformer is None


def test_single_line_golden_and_describe(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    from ampergate.cli import app

    res = CliRunner().invoke(app, ["substation-diagram", str(EXAMPLE), "--out", str(tmp_path)])
    assert res.exit_code == 0, res.output
    golden = EXAMPLE.parent.parent / "tests" / "golden"
    for name in ("substation-sld.agd.json", "substation-sld.tr.svg"):
        assert (tmp_path / name).read_bytes() == (golden / f"substation-office.{name}").read_bytes(), name
    res = CliRunner().invoke(app, ["describe", str(tmp_path / "substation-sld.agd.json"), "--spec", str(EXAMPLE)])
    assert "refs not in spec: none" in res.output and "text over box: none" in res.output
    assert "inside sheet: yes" in res.output


def test_single_line_structure() -> None:
    from ampergate.calc import calculate
    from ampergate.drawing.model import SymbolRef
    from ampergate.layout.substation_sld import layout_substation_sld

    spec = load_spec(EXAMPLE)
    drawing = layout_substation_sld(spec, calculate(spec))
    assert drawing is not None
    drawn = [(i.ref, i.name) for i in drawing.items if isinstance(i, SymbolRef) and i.ref != "sheet"]
    assert drawn == [
        ("mv-in", "mv-incoming"),
        ("mv-meter", "mv-metering"),
        ("mv-tr", "mv-transformer"),
        ("tr1", "transformer"),
        ("main", "breaker"),
        *((ref, name) for ref in ("f1", "f2", "plant") for name in ("breaker", "panel")),
    ]
    apartment = load_spec(EXAMPLE.parent / "apartment-block.yaml")
    assert layout_substation_sld(apartment, calculate(apartment)) is None
