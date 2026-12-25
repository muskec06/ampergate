# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Findings that need a gap in the data pack, which no spec patch (seed) can produce."""

from __future__ import annotations

from pathlib import Path

from ampergate.calc import calculate
from ampergate.rules.builtin import run_checks
from ampergate.spec import load_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def test_enclosure_busbar_and_breaking_capacity_missing() -> None:
    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    assert calc.modules is not None and calc.main_devices is not None and calc.short_circuit is not None
    before = {(f.rule_id, f.element_id) for f in run_checks(spec, calc).findings}
    lift = calc.modules.panels["lift"].model_copy(update={"enclosure": None})
    point = calc.short_circuit.points[0]
    calc = calc.model_copy(
        update={
            "modules": calc.modules.model_copy(update={"panels": {**calc.modules.panels, "lift": lift}}),
            "main_devices": calc.main_devices.model_copy(update={"busbar": None}),
            "short_circuit": calc.short_circuit.model_copy(
                update={"points": [point.model_copy(update={"breaking_ka": None}), *calc.short_circuit.points[1:]]}
            ),
        }
    )
    new = {(f.rule_id, f.element_id) for f in run_checks(spec, calc).findings} - before
    assert {("AG-ENC-001", "lift"), ("AG-BUS-001", "main"), ("AG-SC-003", point.id)} <= new
