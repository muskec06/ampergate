# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Voltage drop, hand-calculated. Phase voltage 400 / sqrt(3) = 230.94 V.
Illustrative pack: R = 18 / mm2 ohm/km (1.5 mm2: 12, 4 mm2: 4.5), X = 0.08 ohm/km."""

from __future__ import annotations

from typing import Any

import pytest

from ampergate.calc import calculate
from ampergate.calc.vdrop import FORMULA_VERIFIED
from ampergate.report import summary_text
from ampergate.rules.builtin import run_checks
from ampergate.spec import parse_spec

DEFAULTS = {
    "cable_type_1ph": "cu-demo-3c",
    "cable_type_3ph": "cu-demo-5c",
    "breaker_series": ["mcb-demo-c", "mccb-demo"],
    "installation": "demo-b",
}


def data(panels: list[dict[str, Any]], vd: dict[str, Any] | None = None) -> dict[str, Any]:
    limits: dict[str, Any] = {"cable_breaker_coordination": {"source": "test rule"}}
    if vd is not None:
        limits["voltage_drop_pct"] = vd
    return {
        "project": {
            "name": "T",
            "profile": "none",
            "power_factor": 1.0,
            "data_pack": "illustrative",
            "defaults": DEFAULTS,
        },
        "supply": {"voltage_v": 400, "phases": 3, "system": "TN-S"},
        "limits": limits,
        "panels": panels,
    }


def one(circuit: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"id": "main", "name": "Main", "circuits": [{"id": "a", "kind": "socket", **circuit}]}]


def test_single_phase() -> None:
    """2309.4 W, pf 1: I = 10.00 A -> 10 A breaker -> 1.5 mm2 (R 12). L 20 m, b 2, sin 0:
    u = 2 * 10 * 0.020 * 12 = 4.80 V; 100 * 4.80 / 230.94 = 2.078 %."""
    vd = calculate(parse_spec(data(one({"power_w": 2309.4, "length_m": 20})))).voltage_drop
    assert vd is not None
    item = vd.items["main-a"]
    assert (item.b, item.r_ohm_per_km) == (2, 12)
    assert item.drop_v == pytest.approx(4.80, abs=1e-3)
    assert item.drop_pct == pytest.approx(2.078, abs=1e-3)
    assert item.cumulative_pct == item.drop_pct
    assert not vd.formula_verified and not FORMULA_VERIFIED


def test_three_phase_with_reactance() -> None:
    """10 kW L123, pf 0.8: I = 10000 / (sqrt(3) * 400 * 0.8) = 18.042 A -> 20 A -> 4 mm2 (21 A; R 4.5).
    L 50 m, b 1: u = 18.042 * 0.050 * (4.5 * 0.8 + 0.08 * 0.6) = 0.9021 * 3.648 = 3.291 V -> 1.425 %."""
    circuit = {"kind": "motor", "power_w": 10000, "phase": "L123", "power_factor": 0.8, "length_m": 50}
    vd = calculate(parse_spec(data(one(circuit)))).voltage_drop
    assert vd is not None
    item = vd.items["main-a"]
    assert item.b == 1 and item.r_ohm_per_km == 4.5
    assert item.drop_v == pytest.approx(3.291, abs=1e-3)
    assert item.drop_pct == pytest.approx(1.425, abs=1e-3)


def sub_panels(length: float | None = 20) -> list[dict[str, Any]]:
    """Single-phase sub-panel, one 2309.4 W circuit: I 10 A, feeder 10 A breaker, 1.5 mm2, 10 m:
    feeder u = 2 * 10 * 0.010 * 12 = 2.40 V = 1.039 %; circuit (20 m) 2.078 %; cumulative 3.118 %."""
    circuit: dict[str, Any] = {"id": "x", "kind": "socket", "power_w": 2309.4}
    if length is not None:
        circuit["length_m"] = length
    return [
        {"id": "main", "name": "Main"},
        {"id": "sub", "name": "Sub", "parent": "main", "feeder": {"length_m": 10, "phases": 1}, "circuits": [circuit]},
    ]


def test_cumulative() -> None:
    vd = calculate(parse_spec(data(sub_panels()))).voltage_drop
    assert vd is not None
    assert vd.items["sub"].cumulative_pct == pytest.approx(1.039, abs=1e-3)
    assert vd.items["sub-x"].cumulative_pct == pytest.approx(3.118, abs=1e-3)


def test_not_calculated_listed() -> None:
    spec = parse_spec(data(sub_panels(length=None)))
    vd = calculate(spec).voltage_drop
    assert vd is not None and vd.not_calculated == ["sub-x"]
    text = summary_text(run_checks(spec, calculate(spec)), "en")
    assert "voltage drop not calculated (no length or cable) for 1 elements: sub-x" in text


def lim(value: float, scope: str) -> dict[str, Any]:
    return {"value": value, "scope": scope, "source": "test limit", "verified": True}


def findings(vd: dict[str, Any]) -> list[tuple[str, str, float | None]]:
    spec = parse_spec(data(sub_panels(), vd))
    return [(f.rule_id, f.element_id, f.value) for f in run_checks(spec, calculate(spec)).findings]


def test_limits_scope_and_fallback() -> None:
    """Circuit 2.08 % segment, 3.12 % cumulative; feeder 1.04 %."""
    assert findings({"final": lim(3, "cumulative")}) == [("AG-VD-001", "sub-x", 3.12)]
    assert findings({"final": lim(3, "segment")}) == []
    assert findings({"socket": lim(2, "segment"), "final": lim(9, "cumulative")}) == [("AG-VD-001", "sub-x", 2.08)]
    assert findings({"feeder": lim(1, "cumulative")}) == [("AG-VD-001", "sub", 1.04)]


def test_finding_unverified_while_formula_is() -> None:
    spec = parse_spec(data(sub_panels(), {"final": lim(3, "cumulative")}))
    f = run_checks(spec, calculate(spec)).findings[0]
    assert not f.verified
    assert f.source.startswith("test limit; formula: IEC 60364-5-52")


def test_skips() -> None:
    spec = parse_spec(data(sub_panels()))
    assert ("AG-VD-001", "no-limit") in [(s.rule_id, s.reason) for s in run_checks(spec, calculate(spec)).skipped]
    d = data(sub_panels(), {"final": lim(3, "cumulative")})
    del d["limits"]["cable_breaker_coordination"]
    spec = parse_spec(d)
    skipped = [(s.rule_id, s.reason) for s in run_checks(spec, calculate(spec)).skipped]
    assert ("AG-VD-001", "no-cable-selection") in skipped
