# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Lightning protection quantities: hand case, designed values, findings, spec checks."""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import yaml

from ampergate.calc import calculate
from ampergate.rules.builtin import run_checks
from ampergate.spec import Spec, SpecError, load_spec, parse_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def test_hand_case() -> None:
    # P = 2 (20 + 15) = 70 m; ceil(70 / 15) = 5 > least 2; mesh 15 m: 2 lines of 20 m + 3 lines of 15 m
    lr = calculate(load_spec(EXAMPLE)).lightning
    assert lr is not None
    assert lr.perimeter_m == 70 and lr.required_down == 5 and lr.designed_down == 5
    assert lr.mean_spacing_m == 14
    assert (lr.lines_along_length, lr.lines_along_width) == (2, 3)
    assert lr.roof_conductor_m == 85 and lr.down_conductor_m == 75


def _with(**over: object) -> Spec:
    spec = load_spec(EXAMPLE)
    assert spec.lightning is not None
    return spec.model_copy(update={"lightning": spec.lightning.model_copy(update=over)})


def test_findings() -> None:
    spec = _with(down_conductors=3, mesh_m=20.0)
    lps = {f.rule_id: f for f in run_checks(spec, calculate(spec)).findings if f.rule_id.startswith("AG-LPS")}
    assert set(lps) == {"AG-LPS-001", "AG-LPS-002"}
    assert lps["AG-LPS-001"].value == 3 and lps["AG-LPS-001"].limit == 5
    assert lps["AG-LPS-002"].value == 20 and lps["AG-LPS-002"].limit == 15 and not lps["AG-LPS-002"].verified
    ok = _with(down_conductors=6, mesh_m=10.0)
    assert not [f for f in run_checks(ok, calculate(ok)).findings if f.rule_id.startswith("AG-LPS")]


def test_least_count_wins() -> None:
    spec = load_spec(EXAMPLE)
    assert spec.lightning is not None
    lp = spec.lightning.model_copy(
        update={"min_down_conductors": spec.lightning.min_down_conductors.model_copy(update={"value": 8})}
    )
    lr = calculate(spec.model_copy(update={"lightning": lp})).lightning
    assert lr is not None and lr.required_down == 8


def test_unknown_electrode() -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    bad = copy.deepcopy(data)
    bad["lightning"]["electrodes"] = ["nope"]
    with pytest.raises(SpecError) as err:
        parse_spec(bad)
    assert "nope" in "\n".join(err.value.lines)


def test_perimeter_point() -> None:
    from ampergate.layout.lightning import perimeter_point

    assert perimeter_point(0, 20, 15) == (0, 0, "b")
    assert perimeter_point(25, 20, 15) == (20, 5, "r")
    assert perimeter_point(40, 20, 15) == (15, 15, "t")
    assert perimeter_point(60, 20, 15) == (0, 10, "l")


def test_scheme_golden_and_cli(tmp_path: Path) -> None:
    import io

    import ezdxf
    from typer.testing import CliRunner

    from ampergate.cli import app

    golden = Path(__file__).parent / "golden"
    result = CliRunner().invoke(app, ["lightning", str(EXAMPLE), "--out", str(tmp_path)])
    assert result.exit_code == 0, result.output
    for name in ("lightning.agd.json", "lightning.en.svg", "lightning.tr.svg"):
        assert (tmp_path / name).read_bytes() == (golden / f"apartment-block.{name}").read_bytes()
    doc = ezdxf.read(io.StringIO((tmp_path / "lightning.en.dxf").read_text(encoding="utf-8")))  # pyright: ignore
    assert not doc.audit().has_errors
    result = CliRunner().invoke(app, ["describe", str(tmp_path / "lightning.agd.json"), "--spec", str(EXAMPLE)])
    assert "refs not in spec: none" in result.output and "text over box: none" in result.output
    agd = (tmp_path / "lightning.agd.json").read_text(encoding="utf-8")
    assert agd.count('"key": "lps.down"') == 5


@pytest.mark.parametrize(("length", "width"), [(20, 15), (90, 12), (8, 60), (5, 5)])
def test_plan_is_clean_for_any_shape(length: float, width: float) -> None:
    from ampergate.layout.lightning import layout_lightning
    from tests.drawing_checks import check_inside, check_overlaps

    spec = _with(length_m=length, width_m=width)
    drawing = layout_lightning(spec, calculate(spec))
    assert drawing is not None
    check_overlaps(drawing)
    check_inside(drawing)
