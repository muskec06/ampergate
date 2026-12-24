# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Lumen method: hand-calculated room, UF interpolation and clamping, findings."""

from __future__ import annotations

from pathlib import Path

import pytest

from ampergate.calc import calculate
from ampergate.calc.lighting import light_room, room_index, utilisation
from ampergate.data import load_pack
from ampergate.data.model import UfTable
from ampergate.rules.builtin import run_checks
from ampergate.spec import load_spec
from ampergate.spec.model import Room

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def _room(**over: object) -> Room:
    data: dict[str, object] = {
        "id": "r1",
        "name": "Office",
        "length_m": 6,
        "width_m": 4,
        "height_m": 2.8,
        "work_plane_m": 0.75,
        "required_lux": {"value": 500, "source": "test"},
        "maintenance_factor": {"value": 0.8, "source": "test"},
        "reflectances": {"ceiling": 0.7, "wall": 0.5, "floor": 0.2},
        "luminaire": "led-panel-demo",
    }
    data.update(over)
    return Room.model_validate(data)


def test_hand_case_office() -> None:
    # k = 24 / (2.05 * 10) = 1.1707; UF = 0.50 + 0.08 * 0.1707 / 0.5 = 0.5273
    # N = ceil(500 * 24 / (3600 * 0.5273 * 0.8)) = ceil(7.90) = 8; E = 8 * 1518.7 / 24 = 506.2 lx
    res = light_room(_room(), load_pack("illustrative"))
    assert res.room_index == pytest.approx(1.1707, abs=1e-4)
    assert res.utilisation == pytest.approx(0.5273, abs=1e-4)
    assert res.count == 8 and not res.count_given
    assert res.achieved_lux == pytest.approx(506.22, abs=0.01)
    assert res.power_w == 288 and res.power_density_w_m2 == 12


def test_mounting_height_and_given_count() -> None:
    assert room_index(_room(mounting_m=2.5)) == pytest.approx(24 / (1.75 * 10))
    res = light_room(_room(count=4), load_pack("illustrative"))
    assert res.count == 4 and res.count_given and res.achieved_lux < 500


def test_utilisation_interpolation_and_clamp() -> None:
    table = UfTable(reflectances=[0.7, 0.5, 0.2], points=[[1.0, 0.5], [2.0, 0.6]])
    assert utilisation(table, 1.5) == pytest.approx((0.55, False))
    assert utilisation(table, 0.5) == (0.5, True)
    assert utilisation(table, 3.0) == (0.6, True)
    assert utilisation(table, 2.0) == (0.6, False)


def test_findings() -> None:
    spec = load_spec(EXAMPLE)
    rooms = [r.model_copy(update={"count": 2}) if r.id == "r-office" else r for r in spec.rooms]
    rooms = [
        r.model_copy(update={"reflectances": r.reflectances.model_copy(update={"wall": 0.3})})
        if r.id == "r-corridor"
        else r
        for r in rooms
    ]
    spec = spec.model_copy(update={"rooms": rooms})
    report = run_checks(spec, calculate(spec))
    got = {(f.rule_id, f.element_id): f for f in report.findings if f.rule_id.startswith("AG-LUX")}
    assert set(got) == {("AG-LUX-001", "r-office"), ("AG-LUX-002", "r-corridor")}
    lux = got[("AG-LUX-001", "r-office")]
    assert lux.limit == 500 and lux.unit == "lx" and lux.limit_origin == "spec" and not lux.verified
