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
