# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Selection against the illustrative pack (data/illustrative): demo-b ampacities
1.5 mm2 11 A, 2.5 mm2 16 A, 4 mm2 21 A; demo-a 95 mm2 180 A; series mcb-demo-c 6..63 A,
mccb-demo 80..250 A (three-pole only)."""

from __future__ import annotations

from typing import Any

import pytest

from ampergate.calc import calculate
from ampergate.calc.select import Selection
from ampergate.rules.builtin import run_checks
from ampergate.spec import SpecError, parse_spec

RULE = {"source": "test rule", "verified": False}
DEFAULTS = {
    "cable_type_1ph": "cu-demo-3c",
    "cable_type_3ph": "cu-demo-5c",
    "breaker_series": ["mcb-demo-c", "mccb-demo"],
    "installation": "demo-b",
}


def data(circuits: list[dict[str, Any]], rule: bool = True, **limits: Any) -> dict[str, Any]:
    lim: dict[str, Any] = dict(limits)
    if rule:
        lim["cable_breaker_coordination"] = RULE
    return {
        "project": {
            "name": "T",
            "profile": "none",
            "power_factor": 1.0,
            "data_pack": "illustrative",
            "defaults": DEFAULTS,
        },
        "supply": {"voltage_v": 400, "phases": 3, "system": "TN-S"},
        "limits": lim,
        "panels": [{"id": "main", "name": "Main", "circuits": circuits}],
    }


def sel(circuit: dict[str, Any], **limits: Any) -> Selection:
    result = calculate(parse_spec(data([{"id": "a", "kind": "socket", **circuit}], **limits))).selection
    assert result is not None
    return result.items["main-a"]


def rules_of(d: dict[str, Any]) -> list[tuple[str, str]]:
    spec = parse_spec(d)
    return [(f.rule_id, f.element_id) for f in run_checks(spec, calculate(spec)).findings]


def test_select_exact_fit() -> None:
    """2309.4 W at 230.94 V, pf 1: I_B = 10.00 A -> breaker 10 A (10 >= 10) -> 1.5 mm2 (11 A >= 10 A)."""
    s = sel({"power_w": 2309.4})
    assert s.breaker is not None and s.breaker.rated_a == 10 and s.breaker.series == "mcb-demo-c"
    assert s.cable is not None and (s.cable.type, s.cable.mm2, s.cable.ampacity_a) == ("cu-demo-3c", 1.5, 11)
    assert s.problems == []


def test_select_next_step() -> None:
    """2400 W: I_B = 2400 / 230.94 = 10.39 A -> 16 A -> 1.5 mm2 has 11 A < 16, 2.5 mm2 has 16 A -> 2.5 mm2."""
    s = sel({"power_w": 2400})
    assert s.breaker is not None and s.breaker.rated_a == 16
    assert s.cable is not None and s.cable.mm2 == 2.5


def test_min_cross_section() -> None:
    """Same 10 A load with a 4 mm2 socket minimum: 1.5 and 2.5 mm2 are skipped -> 4 mm2."""
    s = sel({"power_w": 2309.4}, min_cross_section_mm2={"socket": {"value": 4, "source": "test min"}})
    assert s.cable is not None and s.cable.mm2 == 4 and s.min_mm2 == 4


def test_three_phase_to_mccb() -> None:
    """70 kW L123: I_B = 70000 / (sqrt(3) * 400) = 101.04 A; mcb max 63 A -> mccb 125 A;
    demo-b 5-core: 50 mm2 96 A < 125, 70 mm2 120 A < 125, 95 mm2 144 A -> 95 mm2."""
    s = sel({"power_w": 70000, "phase": "L123"})
    assert s.design_current_a == pytest.approx(101.04, abs=0.01)
    assert s.breaker is not None and (s.breaker.series, s.breaker.rated_a) == ("mccb-demo", 125)
    assert s.cable is not None and (s.cable.type, s.cable.mm2) == ("cu-demo-5c", 95)


def test_no_breaker_and_no_cable() -> None:
    """200 kW L123: 288.7 A > 250 A -> AG-SEL-003. 160 kW: 230.9 A -> 250 A; largest demo-b 144 A -> AG-SEL-005."""
    assert sel({"power_w": 200000, "phase": "L123"}).problems == ["no-breaker"]
    assert sel({"power_w": 160000, "phase": "L123"}).problems == ["no-cable"]
    assert rules_of(data([{"id": "a", "kind": "motor", "power_w": 200000, "phase": "L123"}])) == [
        ("AG-SEL-003", "main-a")
    ]


def test_given_breaker_too_small() -> None:
    """I_B 10.39 A with a given 6 A breaker -> AG-SEL-001 (value 6, limit 10.39)."""
    d = data([{"id": "a", "kind": "socket", "power_w": 2400, "breaker": {"series": "mcb-demo-c", "rated_a": 6}}])
    spec = parse_spec(d)
    f = run_checks(spec, calculate(spec)).findings
    assert [(x.rule_id, x.value, x.limit, x.source) for x in f] == [("AG-SEL-001", 6, 10.39, "test rule")]


def test_given_cable_checks() -> None:
    """Breaker 16 A with a given 1.5 mm2 (11 A) -> AG-SEL-002; below a 2.5 mm2 minimum -> AG-SEL-004."""
    circuit = {"id": "a", "kind": "socket", "power_w": 2400, "cable": {"type": "cu-demo-3c", "mm2": 1.5}}
    mins = {"socket": {"value": 2.5, "source": "min source"}}
    spec = parse_spec(data([circuit], min_cross_section_mm2=mins))
    f = run_checks(spec, calculate(spec)).findings
    assert [(x.rule_id, x.value, x.limit) for x in f] == [("AG-SEL-002", 11, 16), ("AG-SEL-004", 1.5, 2.5)]
    assert f[1].source == "min source"


def test_feeder_uses_largest_phase_current() -> None:
    """Three-phase sub-panel with 4618.8 W on L1 only: L1 current 20.00 A -> feeder breaker 20 A."""
    d = data([])
    d["panels"].append(
        {
            "id": "sub",
            "name": "Sub",
            "parent": "main",
            "feeder": {"length_m": 10},
            "circuits": [{"id": "x", "kind": "fixed-load", "power_w": 4618.8, "phase": "L1"}],
        }
    )
    result = calculate(parse_spec(d)).selection
    assert result is not None
    feeder = result.items["sub"]
    assert feeder.design_current_a == pytest.approx(20.0, abs=1e-3)
    assert feeder.breaker is not None and feeder.breaker.rated_a == 20


def test_spare_not_selected() -> None:
    result = calculate(parse_spec(data([{"id": "s", "kind": "spare"}]))).selection
    assert result is not None and result.items == {}


def test_skipped_without_rule_or_pack() -> None:
    spec = parse_spec(data([{"id": "a", "kind": "socket", "power_w": 100}], rule=False))
    assert calculate(spec).selection is None
    assert ("AG-SEL", "no-rule") in [(s.rule_id, s.reason) for s in run_checks(spec, calculate(spec)).skipped]
    d = data([{"id": "a", "kind": "socket", "power_w": 100}])
    del d["project"]["data_pack"]
    del d["project"]["defaults"]
    spec = parse_spec(d)
    assert ("AG-SEL", "no-data-pack") in [(s.rule_id, s.reason) for s in run_checks(spec, calculate(spec)).skipped]


@pytest.mark.parametrize(
    ("circuit", "expected"),
    [
        ({"cable": {"type": "zz", "mm2": 1.5}}, "circuits[main-a].cable.type: 'zz' not in pack illustrative"),
        ({"cable": {"type": "cu-demo-3c", "mm2": 3}}, "circuits[main-a].cable.mm2: 3 not in cable type cu-demo-3c"),
        ({"breaker": {"series": "zz", "rated_a": 6}}, "circuits[main-a].breaker.series: 'zz' not in pack illustrative"),
        ({"breaker": {"series": "mcb-demo-c", "rated_a": 7}}, "circuits[main-a].breaker.rated_a: 7 not in series"),
    ],
)
def test_pack_key_errors(circuit: dict[str, Any], expected: str) -> None:
    with pytest.raises(SpecError) as info:
        parse_spec(data([{"id": "a", "kind": "socket", "power_w": 100, **circuit}]))
    assert any(expected in line for line in info.value.lines), info.value.lines


def test_unknown_defaults() -> None:
    d = data([])
    d["project"]["defaults"] = {**DEFAULTS, "cable_type_1ph": "zz", "breaker_series": ["yy"]}
    with pytest.raises(SpecError) as info:
        parse_spec(d)
    assert info.value.lines == [
        "project.defaults: cable type 'zz' not in pack illustrative",
        "project.defaults: breaker series 'yy' not in pack illustrative",
    ]
