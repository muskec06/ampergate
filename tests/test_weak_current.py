# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Weak-current risers (phase 11)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.drawing.model import SymbolRef
from ampergate.i18n.errors import AgError
from ampergate.layout.weak_riser import layout_weak_riser
from ampergate.rules.builtin import run_checks
from ampergate.spec import load_spec
from ampergate.spec.load import parse_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def test_expansion() -> None:
    """tv: 3 per flat (10 flats) + 1 in common; data: 2 per flat; head defaults to the root panel."""
    systems = {s.id: s for s in load_spec(EXAMPLE).weak_current}
    tv, data = systems["tv"], systems["data"]
    assert tv.head == "main" and data.head == "main"
    assert sum(tv.outlets.values()) == 31 and tv.outlets["common"] == 1 and tv.outlets["floor1-1"] == 3
    assert sum(data.outlets.values()) == 20 and "common" not in data.outlets


def test_panel_id_wins_over_template() -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["weak_current"]["systems"][1]["outlets"] = {"flat": 2, "floor1-1": 5}
    data_sys = parse_spec(data).weak_current[1]
    assert data_sys.outlets["floor1-1"] == 5 and data_sys.outlets["floor1-2"] == 2


@pytest.mark.parametrize(
    ("change", "text"),
    [
        ({"outlets": {"nowhere": 1}}, "nowhere"),
        ({"head": "common", "outlets": {"flat": 1}}, "common"),
        ({"id": "main"}, "main"),
        ({"head": "nowhere"}, "nowhere"),
    ],
)
def test_validation(change: dict[str, object], text: str) -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["weak_current"]["systems"][1].update(change)
    with pytest.raises(AgError) as err:
        parse_spec(data)
    assert text in str(err.value.lines)


def test_quantities_hand_case() -> None:
    """data: 2 outlets per flat; risers 2 x (6 + 9 + 12 + 15 + 18) = 120 m; tv adds common (5 m)
    -> 125 m; tv outlet cable 31 outlets x 8 m = 248 m; data has no allowance -> None."""
    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    systems = {w.id: w for w in calc.weak_current}
    assert systems["data"].riser_total_m == 120 and systems["data"].outlet_cable_total_m is None
    assert systems["tv"].riser_total_m == 125 and systems["tv"].outlet_cable_total_m == 248
    assert systems["tv"].total_outlets == 31
    assert "AG-WC-001" not in {f.rule_id for f in run_checks(spec, calc).findings}


def test_head_below_root_counts_from_head() -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["weak_current"]["systems"][0].update({"head": "common", "outlets": {"common": 2, "lift": 1}})
    systems = {w.id: w for w in calculate(parse_spec(data)).weak_current}
    boxes = {b.panel: b.riser_m for b in systems["tv"].boxes}
    assert boxes == {"common": 0, "lift": 30}


def test_riser_golden_and_describe(tmp_path: Path) -> None:
    res = CliRunner().invoke(app, ["weak-current", str(EXAMPLE), "--out", str(tmp_path)])
    assert res.exit_code == 0, res.output
    golden = EXAMPLE.parent.parent / "tests" / "golden"
    for name in ("wc-tv.agd.json", "wc-data.tr.svg"):
        assert (tmp_path / name).read_bytes() == (golden / f"apartment-block.{name}").read_bytes(), name
    for system in ("tv", "data"):
        res = CliRunner().invoke(app, ["describe", str(tmp_path / f"wc-{system}.agd.json"), "--spec", str(EXAMPLE)])
        assert "refs not in spec: none" in res.output and "text over box: none" in res.output


def test_riser_rows_follow_tree() -> None:
    """Head below a junction: head common, space lift -> rows common (depth 0), lift (depth 1)."""
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["weak_current"]["systems"][0].update({"head": "common", "outlets": {"lift": 1}})
    spec = parse_spec(data)
    drawing = layout_weak_riser(spec, calculate(spec), "tv")
    assert drawing is not None
    boxes = [i.ref for i in drawing.items if isinstance(i, SymbolRef) and i.ref != "sheet"]
    assert boxes == ["common", "lift"]
    assert layout_weak_riser(spec, calculate(spec), "missing") is None
