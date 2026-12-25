# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Short-circuit impedances (phase 9 step 01): hand-checked source and cable cases."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from ampergate.calc import calculate
from ampergate.calc.shortcircuit import Impedance, impedances, source_impedance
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
