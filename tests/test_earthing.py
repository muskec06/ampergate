# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Earth resistance: hand-calculated cases for the ETTY Ek-K formulas (rho = 100 ohm m)."""

from __future__ import annotations

import math
from typing import Any

import pytest

from ampergate.calc.load import calculate
from ampergate.rules.builtin import run_checks
from ampergate.spec import SpecError, parse_spec


def _spec(electrodes: list[dict[str, Any]], soil: float | None = 100, limit: float | None = None) -> Any:
    data: dict[str, Any] = {
        "project": {"name": "T", "profile": "none", "power_factor": 0.9},
        "supply": {"voltage_v": 400, "phases": 3, "system": "TN-S"},
        "earthing": {"electrodes": electrodes},
        "panels": [{"id": "main", "name": "M", "declared_power_w": 1000}],
    }
    if soil is not None:
        data["site"] = {"soil_resistivity": {"value": soil, "source": "assumed for test"}}
    if limit is not None:
        data["limits"] = {"earth_resistance_ohm": {"value": limit, "source": "test limit"}}
    return parse_spec(data)


def _r(spec: Any, eid: str) -> float:
    er = calculate(spec).earthing
    assert er is not None
    r = er.electrodes[eid].resistance_ohm
    assert r is not None
    return round(r, 3)


def test_rod() -> None:
    # 100 / (2 pi 1.5) * ln(4 * 1.5 / 0.02) = 10.6103 * 5.70378 = 60.519
    assert _r(_spec([{"id": "r", "type": "rod", "length_m": 1.5, "diameter_mm": 20}]), "r") == 60.519


def test_strip_with_assumed_d() -> None:
    # 100 / (pi 20) * ln(40 / 0.015) = 1.59155 * 7.88870 = 12.555; d assumed (Ek-K 0.015 m)
    spec = _spec([{"id": "s", "type": "strip", "length_m": 20}])
    assert _r(spec, "s") == 12.555
    er = calculate(spec).earthing
    assert er is not None and er.electrodes["s"].d_assumed


def test_ring() -> None:
    # D = 31.416 / pi = 10 m: 100 / (pi^2 10) * ln(2 pi 10 / 0.015) = 1.01321 * 8.34018 = 8.450
    expected = round(100 / (math.pi**2 * 10) * math.log(2 * math.pi * 10 / 0.015), 3)
    assert _r(_spec([{"id": "g", "type": "ring", "length_m": 10 * math.pi}]), "g") == expected == 8.45


def test_foundation_mesh() -> None:
    # D = sqrt(4 * 400 / pi) = 22.568 m: 100 / (2 * 22.568) = 2.216
    spec = _spec([{"id": "f", "type": "foundation", "length_m": 80, "area_m2": 400}])
    assert _r(spec, "f") == 2.216


def test_plate_and_missing_soil_not_calculated() -> None:
    spec = _spec([{"id": "p", "type": "plate", "length_m": 1, "width_m": 0.5}])
    rep = run_checks(spec, calculate(spec))
    assert [(f.rule_id, f.element_id) for f in rep.findings] == [("AG-EARTH-003", "p")]
    spec = _spec([{"id": "r", "type": "rod", "length_m": 1.5}], soil=None)
    assert [f.rule_id for f in run_checks(spec, calculate(spec)).findings] == ["AG-EARTH-003"]


def test_bounds_and_findings() -> None:
    rods = [{"id": f"r{i}", "type": "rod", "length_m": 1.5, "diameter_mm": 20} for i in range(3)]
    spec = _spec(rods, limit=10)
    er = calculate(spec).earthing
    assert er is not None and er.lower_bound_ohm is not None
    assert round(er.lower_bound_ohm, 3) == round(60.519 / 3, 3)
    rep = run_checks(spec, calculate(spec))
    assert [(f.rule_id, f.value, f.limit) for f in rep.findings] == [("AG-EARTH-001", 20.17, 10)]
    spec = _spec(rods, limit=25)
    rep = run_checks(spec, calculate(spec))
    assert [(f.rule_id, f.value) for f in rep.findings] == [("AG-EARTH-002", 60.52)]
    spec = _spec(rods)
    rep = run_checks(spec, calculate(spec))
    assert not rep.findings and any(s.rule_id == "AG-EARTH-001" for s in rep.skipped)


def test_foundation_needs_area() -> None:
    with pytest.raises(SpecError, match="area_m2"):
        _spec([{"id": "f", "type": "foundation", "length_m": 80}])
