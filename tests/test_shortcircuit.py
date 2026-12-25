# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Short-circuit impedances (phase 9 step 01): hand-checked source and cable cases."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from ampergate.calc import calculate
from ampergate.calc.shortcircuit import Impedance, ik1min_a, impedances, source_impedance
from ampergate.data import load_pack
from ampergate.rules.builtin import run_checks
from ampergate.spec import load_spec
from ampergate.spec.model import SupplySource

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def test_network_source() -> None:
    """Z_Q = 1.05 * 400 / (sqrt(3) * 10 kA) = 0.0242487 ohm; X_Q = 0.995 Z_Q; R_Q = 0.1 X_Q."""
    z, kt = source_impedance(SupplySource(kind="network", ik_ka=10, source="t"), 400)
    assert kt is None
    assert z.x_ohm == pytest.approx(0.0241275, abs=1e-7)
    assert z.r_ohm == pytest.approx(0.00241275, abs=1e-8)


def test_transformer_source() -> None:
    """630 kVA, uk 6 %, Pk 6500 W at 400 V: Z_T = 0.0152381, R_T = 0.0026203, X_T = 0.0150111 ohm;
    x_T = 0.0591063, K_T = 0.9975 / 1.0354638 = 0.963336."""
    src = SupplySource(kind="transformer", sn_kva=630, uk_pct=6, pk_w=6500, source="t")
    z, kt = source_impedance(src, 400)
    assert kt == pytest.approx(0.963336, abs=1e-6)
    assert z.r_ohm == pytest.approx(0.0025242, abs=1e-7)
    assert z.x_ohm == pytest.approx(0.0144608, abs=1e-7)


def test_source_fields_checked() -> None:
    with pytest.raises(ValidationError):
        SupplySource(kind="network", sn_kva=630, source="t")
    with pytest.raises(ValidationError):
        SupplySource(kind="transformer", sn_kva=630, source="t")


def test_example_cumulative() -> None:
    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    assert calc.selection is not None
    assert spec.project.data_pack is not None
    pack = load_pack(spec.project.data_pack)
    sc = impedances(spec, calc.selection, pack)
    assert sc is not None and not sc.method_verified and not sc.source_verified
    assert sc.at["main"] == sc.source  # root panel without a feeder sits at the supply point
    for p in spec.panels:
        if p.parent is None or p.id not in sc.at:
            continue
        sel = calc.selection.items[p.id]
        assert sel.cable is not None and p.feeder is not None
        size = next(s for s in pack.cable_types[sel.cable.type].sizes if s.mm2 == sel.cable.mm2)
        own = Impedance(
            r_ohm=size.r_ohm_per_km * p.feeder.length_m / 1000,
            x_ohm=(size.x_ohm_per_km or 0) * p.feeder.length_m / 1000,
        )
        assert sc.segments[p.id] == own
        expected = sc.at[p.parent] + own
        assert sc.at[p.id].r_ohm == pytest.approx(expected.r_ohm) and sc.at[p.id].x_ohm == pytest.approx(expected.x_ohm)
    for c in spec.circuits:
        if c.id in sc.at:
            assert sc.at[c.id].z_ohm > sc.at[c.panel_id].z_ohm


def test_no_source() -> None:
    spec = load_spec(EXAMPLE)
    spec = spec.model_copy(update={"supply": spec.supply.model_copy(update={"source": None})})
    calc = calculate(spec)
    assert calc.selection is not None
    assert impedances(spec, calc.selection, load_pack("illustrative")) is None


def test_max_fault_currents() -> None:
    """Network 6 kA: Z_Q = 1.05 * 400 / (sqrt(3) * 6 kA) = 40.41 mOhm; |R_Q + jX_Q| = 0.995 * sqrt(1.01) Z_Q
    = 0.99997 Z_Q, so Ik3max at main = 6.0002 kA (the R/X simplification of 6.2.1). A floor
    feeder adds its cable; its Ik3max = c U / (sqrt(3) |Z_main + Z_cable|). All 10 kA breakers break it."""
    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    sc = calc.short_circuit
    assert sc is not None
    assert sc.ik3max_ka["main"] == pytest.approx(6 / (0.995 * 1.01**0.5), abs=1e-9)
    z = sc.impedances.at["floor1-1"]
    assert z.z_ohm * 1000 > 40.41
    assert sc.ik3max_ka["floor1-1"] == pytest.approx(1.05 * 400 / (3**0.5 * z.z_ohm) / 1000)
    main = next(p for p in sc.points if p.id == "main")
    assert main.device == "mccb-demo-160-3p" and main.breaking_ka == 25
    feeder = next(p for p in sc.points if p.id == "floor1-1")
    assert feeder.location == "main" and feeder.breaking_ka == 10
    rules = {f.rule_id for f in run_checks(spec, calc).findings}
    assert not rules & {"AG-SC-001", "AG-SC-003"}


def test_min_fault_hand_case() -> None:
    """Network 6 kA (R_Q 4.0212, X_Q 40.2124 mOhm) and 30 m of 2.5 mm2 (7.2 / 0.08 ohm/km), k_T = 1.56:
    loop R = 0.0040212 + 2 * 1.56 * 0.216 = 0.677941, X = 0.0402124 + 0.0048 = 0.0450124 ohm;
    Ik1min = 0.95 * 230.94 / 0.679434 = 322.906 A."""
    src, _ = source_impedance(SupplySource(kind="network", ik_ka=6, source="t"), 400)
    cable = Impedance(r_ohm=7.2 * 0.03, x_ohm=0.08 * 0.03)
    assert ik1min_a(src, cable, 400 / 3**0.5) == pytest.approx(322.906, abs=1e-3)


def test_min_fault_in_example() -> None:
    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    assert calc.short_circuit is not None
    pump = next(p for p in calc.short_circuit.points if p.id == "common-pump")
    assert pump.instant_trip_a == 60  # mcb-demo-c 6 A x 10 (illustrative pack)
    assert pump.ik1min_a is not None and pump.ik1min_a > pump.instant_trip_a
    assert "AG-SC-002" not in {f.rule_id for f in run_checks(spec, calc).findings}


def test_selectivity_pairs() -> None:
    """common (25 A) feeds lift (16 A): ratio 25 / 16 = 1.5625 < 1.6 (illustrative limit) -> AG-SEL-101.
    Floor feeder 40 A C-curve trips instantly at 400 A; its circuits see about 5.7 kA, so the
    short-circuit zone needs the manufacturer's table -> one AG-SEL-102 per upstream device."""
    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    sc = calc.short_circuit
    assert sc is not None
    lift = next(p for p in sc.pairs if p.downstream == "lift")
    assert lift.upstream == "common" and lift.ratio == pytest.approx(1.5625)
    floor = next(p for p in sc.pairs if p.upstream == "floor1-1")
    assert floor.upstream_instant_a == 400 and floor.current_selective is False
    main = next(p for p in sc.pairs if p.upstream == "main")
    assert main.upstream_instant_a == 1600  # catalogue mccb-demo-160-3p, series mccb-demo x 10
    findings = run_checks(spec, calc).findings
    assert [f.element_id for f in findings if f.rule_id == "AG-SEL-101"] == ["lift"]
    assert len([f for f in findings if f.rule_id == "AG-SEL-102"]) == 12


def test_selectivity_ratio_skipped_without_limit() -> None:
    spec = load_spec(EXAMPLE)
    spec = spec.model_copy(update={"limits": spec.limits.model_copy(update={"selectivity_ratio": None})})
    report = run_checks(spec, calculate(spec))
    assert "AG-SEL-101" in {s.rule_id for s in report.skipped}
