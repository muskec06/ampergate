# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Plumbing risers (phase 13)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from ampergate.data import load_pack
from ampergate.i18n.errors import AgError
from ampergate.spec import load_spec
from ampergate.spec.load import parse_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def _data() -> dict[str, object]:
    return yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))


def test_expansion() -> None:
    spec = load_spec(EXAMPLE)
    cw, dr = spec.plumbing
    assert cw.head == "main" and len(cw.fixtures) == 11 and cw.fixtures["common"] == {"basin": 1}
    assert len(dr.fixtures) == 10 and "common" not in dr.fixtures


def test_unknown_fixture_rejected() -> None:
    data = _data()
    data["plumbing"]["risers"][0]["fixtures"]["common"] = {"bidet-x": 1}  # type: ignore[index]
    with pytest.raises(AgError) as err:
        parse_spec(data)
    assert "bidet-x" in str(err.value.lines)


def test_unknown_key_and_duplicate_id() -> None:
    data = _data()
    data["plumbing"]["risers"][0]["fixtures"]["nowhere"] = {"wc": 1}  # type: ignore[index]
    data["plumbing"]["risers"][1]["id"] = "tv"  # type: ignore[index]
    with pytest.raises(AgError) as err:
        parse_spec(data)
    text = str(err.value.lines)
    assert "nowhere" in text and "tv" in text


def test_pack_steps_rise() -> None:
    pack = load_pack("illustrative")
    assert pack.plumbing is not None
    steps = pack.plumbing.pipe_steps["supply"]
    assert [s.max_units for s in steps] == sorted(s.max_units for s in steps)


def test_units_and_pipe_size_hand_case() -> None:
    """Flat: basin 1 + sink 2 + shower 2 + wc 1 + washing machine 2 = 8 supply units -> DN 20 (<= 12);
    main: 10 x 8 + common basin 1 = 81 -> DN 40 (<= 100). Drainage: 1+1+1+2+1 = 6 -> DN 70; 60 -> DN 100."""
    from ampergate.calc import calculate

    cw, dr = calculate(load_spec(EXAMPLE)).plumbing
    seg = {s.panel: s for s in cw.segments}
    assert seg["main"].units == 81 and seg["main"].dn == 40 and seg["main"].depth == 0
    assert seg["floor1-1"].units == 8 and seg["floor1-1"].dn == 20
    assert seg["common"].units == 1 and seg["common"].dn == 15
    assert cw.total_fixtures == 51 and not cw.pack_verified
    dseg = {s.panel: s for s in dr.segments}
    assert dseg["main"].units == 60 and dseg["main"].dn == 100 and dseg["floor5-2"].dn == 70
    assert "common" not in dseg


def test_no_step_finding() -> None:
    from ampergate.calc import calculate
    from ampergate.rules.builtin import run_checks

    data = _data()
    data["plumbing"]["risers"][0]["fixtures"]["flat"]["shower"] = 5  # type: ignore[index]
    spec = parse_spec(data)
    found = [f for f in run_checks(spec, calculate(spec)).findings if f.rule_id == "AG-PL-001"]
    assert [(f.element_id, f.value, f.limit) for f in found] == [("main", 161.0, 100.0)]


def test_riser_golden_and_describe(tmp_path: Path) -> None:
    from typer.testing import CliRunner

    from ampergate.cli import app

    res = CliRunner().invoke(app, ["plumbing", str(EXAMPLE), "--out", str(tmp_path)])
    assert res.exit_code == 0, res.output
    golden = EXAMPLE.parent.parent / "tests" / "golden"
    for name in ("pl-cw.agd.json", "pl-dr.tr.svg"):
        assert (tmp_path / name).read_bytes() == (golden / f"apartment-block.{name}").read_bytes(), name
    for riser in ("cw", "dr"):
        res = CliRunner().invoke(app, ["describe", str(tmp_path / f"pl-{riser}.agd.json"), "--spec", str(EXAMPLE)])
        assert "refs not in spec: none" in res.output and "text over box: none" in res.output


def test_riser_rows_and_missing() -> None:
    from ampergate.calc import calculate
    from ampergate.drawing.model import SymbolRef
    from ampergate.layout.plumbing_riser import layout_plumbing_riser

    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    drawing = layout_plumbing_riser(spec, calc, "dr")
    assert drawing is not None
    boxes = [i.ref for i in drawing.items if isinstance(i, SymbolRef) and i.ref != "sheet"]
    assert boxes[0] == "main" and len(boxes) == 11 and "common" not in boxes
    assert layout_plumbing_riser(spec, calc, "missing") is None


def test_verified_needs_fixture_types_too() -> None:
    from ampergate.calc.plumbing import plumbing

    pack = load_pack("illustrative")
    assert pack.plumbing is not None
    steps = {k: [s.model_copy(update={"verified": True}) for s in v] for k, v in pack.plumbing.pipe_steps.items()}
    types = {k: f.model_copy(update={"verified": True}) for k, f in pack.plumbing.fixture_types.items()}
    header = pack.header.model_copy(update={"verified": True})
    tables = pack.plumbing.model_copy(update={"pipe_steps": steps})
    spec = load_spec(EXAMPLE)
    assert not plumbing(spec, pack.model_copy(update={"header": header, "plumbing": tables}))[0].pack_verified
    tables = tables.model_copy(update={"fixture_types": types})
    assert plumbing(spec, pack.model_copy(update={"header": header, "plumbing": tables}))[0].pack_verified


def test_sections_without_pack_are_reported() -> None:
    from ampergate.calc import calculate
    from ampergate.rules.builtin import run_checks

    spec = load_spec(EXAMPLE)
    spec = spec.model_copy(update={"project": spec.project.model_copy(update={"data_pack": None, "defaults": None})})
    skipped = {(s.rule_id, s.reason) for s in run_checks(spec, calculate(spec)).skipped}
    assert {(r, "no-data-pack") for r in ("AG-LUX-001", "AG-GEN-001", "AG-PL-001")} <= skipped
