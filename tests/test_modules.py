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


def test_enclosure_selection() -> None:
    from ampergate.calc.modules import choose_enclosure
    from ampergate.data import load_pack

    pack = load_pack("illustrative")
    assert choose_enclosure(9, pack) == "enc-1x12-demo"
    assert choose_enclosure(13, pack) == "enc-2x12-demo"
    assert choose_enclosure(72, pack) == "enc-4x18-demo"
    assert choose_enclosure(145, pack) is None
    calc = calculate(load_spec(EXAMPLE))
    assert calc.modules is not None
    main = calc.modules.panels["main"]
    assert (main.enclosure, main.capacity, main.enclosure_given) == ("enc-4x18-demo", 72, False)


def test_enclosure_findings() -> None:
    from ampergate.rules.builtin import run_checks

    spec = load_spec(EXAMPLE)
    panels = [
        p.model_copy(update={"enclosure": "enc-1x12-demo"}) if p.id in ("main", "floor1-1") else p for p in spec.panels
    ]
    spec = spec.model_copy(update={"panels": panels})
    found = {(f.rule_id, f.element_id) for f in run_checks(spec, calculate(spec)).findings}
    assert ("AG-ENC-002", "main") in found
    # floor1-1: 7 modules + 2 spare = 9 fit in 12; no finding
    assert not any(e == "floor1-1" for r, e in found if r.startswith("AG-ENC"))
