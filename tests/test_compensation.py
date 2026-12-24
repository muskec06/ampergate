# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Compensation: hand-calculated cases (Q_C = P (tan phi1 - tan phi2))."""

from __future__ import annotations

import math
from typing import Any

import pytest

from ampergate.calc.compensation import choose_steps
from ampergate.calc.load import calculate
from ampergate.rules.builtin import run_checks
from ampergate.spec import SpecError, parse_spec

SIZES = [2500.0, 5000.0, 10000.0, 20000.0]


def _spec(comp: dict[str, Any], profile: str = "tr-interior") -> Any:
    return parse_spec(
        {
            "project": {"name": "T", "profile": profile, "power_factor": 0.8, "data_pack": "illustrative"},
            "supply": {"voltage_v": 400, "phases": 3, "system": "TN-S"},
            "compensation": {"panel": "main", "source": "test", **comp},
            "panels": [{"id": "main", "name": "M", "declared_power_w": 100000}],
        }
    )


def test_choose_steps() -> None:
    assert choose_steps(42131.6, SIZES, 6) == [20000, 20000, 2500]
    assert choose_steps(0, SIZES, 6) == []
    assert choose_steps(5000, SIZES, 6) == [5000]
    assert choose_steps(130000, SIZES, 6) is None


def test_hand_case_100kw_pf08_to_095() -> None:
    # Q1 = 100000 * 0.75 = 75000 var; tan(acos 0.95) = 0.32868; Q_req = 42131.6 var
    calc = calculate(_spec({"target_power_factor": 0.95, "step_series": "cap-demo"}))
    c = calc.compensation
    assert c is not None
    assert round(c.reactive_var, 3) == 75000
    assert round(c.required_var, 1) == round(75000 - 100000 * math.tan(math.acos(0.95)), 1) == 42131.6
    assert c.steps_var == [20000, 20000, 2500] and c.bank_var == 42500
    assert round(c.ratio_after_pct, 6) == 32.5
    assert c.reached and not c.formula_verified


def test_findings_ratio_and_not_reached() -> None:
    spec = _spec({"target_power_factor": 0.95, "step_series": "cap-demo"})
    rep = run_checks(spec, calculate(spec))
    comp = [f for f in rep.findings if f.rule_id.startswith("AG-COMP")]
    # 125 kVA apparent demand -> the 50 kVA band (20 %) of tr-interior applies; 32.5 % is above it
    assert [(f.rule_id, f.value, f.limit, f.verified) for f in comp] == [("AG-COMP-001", 32.5, 20, False)]
    spec = _spec({"target_power_factor": 0.99})
    rep = run_checks(spec, calculate(spec))
    ids = [f.rule_id for f in rep.findings if f.rule_id.startswith("AG-COMP")]
    assert ids == ["AG-COMP-001", "AG-COMP-002"] or ids == ["AG-COMP-002", "AG-COMP-001"]


def test_no_limit_is_skipped() -> None:
    spec = _spec({"target_power_factor": 0.95, "step_series": "cap-demo"}, profile="none")
    rep = run_checks(spec, calculate(spec))
    assert any(s.rule_id == "AG-COMP-001" and s.reason == "no-limit" for s in rep.skipped)


def test_unknown_step_series() -> None:
    with pytest.raises(SpecError) as info:
        _spec({"target_power_factor": 0.95, "step_series": "nope"})
    assert info.value.lines[0].startswith("compensation.step_series:")
