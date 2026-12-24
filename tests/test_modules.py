# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Module counting: hand case for a flat panel and the main panel, spare ratio, no pack."""

from __future__ import annotations

from pathlib import Path

from ampergate.calc import calculate
from ampergate.calc.modules import count_modules
from ampergate.spec import load_spec
from ampergate.spec.model import Limit

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def test_flat_and_main_panels() -> None:
    calc = calculate(load_spec(EXAMPLE))
    assert calc.modules is not None
    flat = calc.modules.panels["floor1-1"]
    # 7 single-phase circuits (one spare) -> 7 modules; 20 % spare -> ceil(1.4) = 2
    assert flat.modules == 7 and flat.spare_modules == 2 and flat.total_modules == 9
    main = calc.modules.panels["main"]
    # 10 flats: meter 4 + 1P breaker 1; common: three-phase meter 7 + 3P breaker 3
    assert main.modules == 60 and main.spare_modules == 12
    assert [d.kind for d in main.devices[:2]] == ["meter", "breaker"]


def test_spare_from_spec_and_no_pack() -> None:
    spec = load_spec(EXAMPLE)
    spec = spec.model_copy(
        update={"limits": spec.limits.model_copy(update={"panel_spare_pct": Limit(value=50, source="test")})}
    )
    calc = calculate(spec)
    assert calc.modules is not None and calc.modules.panels["floor1-1"].spare_modules == 4
    assert count_modules(spec, calc, None) is None
