# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Short-circuit impedances: supply source plus cables (phase 9 step 01, D-070).

Method after IEC 60909-0:2016 (METHOD_SOURCE), low-voltage simplifications; not yet confirmed by
the owner, so METHOD_VERIFIED is false and every result is marked unverified.

Source impedance (positive sequence, ohm, at the supply voltage U_n = supply.voltage_v):
- network:     Z_Q = c_max * U_n / (sqrt(3) * I"kQ);  X_Q = 0.995 * Z_Q;  R_Q = 0.1 * X_Q
- transformer: Z_T = (u_k / 100) * U_n^2 / S_rT;  R_T = P_k * U_n^2 / S_rT^2 (0 when P_k is not
  given);  X_T = sqrt(Z_T^2 - R_T^2);  both multiplied by the correction factor
  K_T = 0.95 * c_max / (1 + 0.6 * x_T), x_T = X_T / (U_n^2 / S_rT). The medium-voltage network
  in front of the transformer is taken as infinitely strong (gives the higher fault current).
Cable: R = r * L / 1000, X = x * L / 1000 from the data pack values per km (x = 0 when absent).

Maximum three-phase fault current (step 02): I"k3max = c_max * U_n / (sqrt(3) * |Z_k|) with Z_k the
impedance at the point. Each protective device is checked at the busbar it sits on (feeder breaker:
the parent panel; circuit breaker: its panel; incoming device of the root panel: the root panel)
against its breaking capacity from the data pack (series `breaking_ka`, catalogue device
`breaking_ka`). Single-phase circuits are checked against the three-phase value (the highest fault
current at that busbar).

Minimum fault current (step 03), phase to protective conductor at the end of each protected
element (feeder: the child panel busbar; circuit: the circuit end), TN systems:
    I"k1min = c_min * U_0 / |Z_src + 2 * (k_T * R_cab + j X_cab)|
- Z_src: source impedance; with Z(0) = Z(1) at the source the single-line-to-earth fault current
  at the source is c U_0 / |Z(1)| (IEC 60909-0:2016, 4.2.4 / 6.3), so Z_src enters once.
- R_cab, X_cab: the cables from the supply point to the fault; protective conductor taken equal to
  the phase conductor (same cross-section and path), hence the factor 2.
- k_T = 1 + 0.004 (theta_e - 20) with theta_e = THETA_E_C, the conductor temperature at the end of
  the fault (IEC 60909-0:2016 eq. (33)); pack resistances are taken as 20 degC values.
Compared with the instantaneous trip current I_a = instant_trip_x * I_n of the breaker series
(data pack), after the condition Z_s x I_a <= U_0 of IEC 60364-4-41:2005, 411.4.4.

Selectivity (step 04), simplified, for every pair of an upstream device (the one protecting a
busbar) and a downstream device sitting on that busbar:
- overload zone: ratio of rated currents I_n,up / I_n,down, compared by the rules with the profile
  limit `selectivity_ratio`;
- short-circuit zone: current selectivity is shown only up to the upstream instantaneous trip
  current; where I"k3max at the downstream device is above it, selectivity needs the manufacturer's
  selectivity table (SEL_SOURCE).

Impedance at a panel = source + every feeder from the root panel down to it; at a circuit end =
its panel + the circuit cable. Elements without a length or a cable are listed as not calculated,
and everything below them as well.
"""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict

from ampergate.calc.maindevices import MainDevicesResult
from ampergate.calc.select import SelectionResult
from ampergate.data.model import DataPack
from ampergate.spec.model import Spec, SupplySource

METHOD_SOURCE = (
    "IEC 60909-0:2016, short-circuit currents in three-phase a.c. systems: Table 1 (voltage factor c), "
    "6.2.1 (network feeder, R_Q = 0.1 X_Q, X_Q = 0.995 Z_Q), 6.3.1 (transformer impedance, K_T)"
)
METHOD_VERIFIED = False
C_MAX = 1.05  # IEC 60909-0:2016 Table 1, low voltage, systems with a tolerance of +6 %
C_MIN = 0.95  # IEC 60909-0:2016 Table 1, low voltage
THETA_E_C = 160.0  # assumed end-of-fault conductor temperature for PVC insulation (to confirm)
MIN_SOURCE = (
    "IEC 60909-0:2016 Table 1 (c_min), eq. (33) (conductor temperature); IEC 60364-4-41:2005, 411.4.4 "
    f"(Z_s x I_a <= U_0); protective conductor equal to the phase conductor; theta_e {THETA_E_C:g} degC"
)


class _R(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Impedance(_R):
    r_ohm: float
    x_ohm: float

    @property
    def z_ohm(self) -> float:
        return math.hypot(self.r_ohm, self.x_ohm)

    def __add__(self, other: Impedance) -> Impedance:
        return Impedance(r_ohm=self.r_ohm + other.r_ohm, x_ohm=self.x_ohm + other.x_ohm)


class ScImpedances(_R):
    method_source: str
    method_verified: bool
    source_kind: str
    source_text: str
    source_verified: bool
    voltage_v: float
    c_max: float
    k_t: float | None
    source: Impedance
    segments: dict[str, Impedance]
    at: dict[str, Impedance]
    not_calculated: list[str]


def source_impedance(src: SupplySource, un_v: float) -> tuple[Impedance, float | None]:
    """Positive-sequence source impedance and K_T (None for a network source)."""
    if src.kind == "network":
        assert src.ik_ka is not None
        zq = C_MAX * un_v / (math.sqrt(3) * src.ik_ka * 1000)
        xq = 0.995 * zq
        return Impedance(r_ohm=0.1 * xq, x_ohm=xq), None
    assert src.sn_kva is not None and src.uk_pct is not None
    sn = src.sn_kva * 1000
    zt = src.uk_pct / 100 * un_v**2 / sn
    rt = (src.pk_w or 0.0) * un_v**2 / sn**2
    xt = math.sqrt(max(zt**2 - rt**2, 0.0))
    kt = 0.95 * C_MAX / (1 + 0.6 * xt / (un_v**2 / sn))
    return Impedance(r_ohm=kt * rt, x_ohm=kt * xt), kt


def impedances(spec: Spec, selection: SelectionResult, pack: DataPack) -> ScImpedances | None:
    """None when the spec has no supply source."""
    src = spec.supply.source
    if src is None:
        return None
    zs, kt = source_impedance(src, spec.supply.voltage_v)
    segments: dict[str, Impedance] = {}
    at: dict[str, Impedance] = {}
    missing: set[str] = set()

    def cable(eid: str, length: float | None) -> Impedance | None:
        sel = selection.items.get(eid)
        if length is None or sel is None or sel.cable is None:
            return None
        size = next(s for s in pack.cable_types[sel.cable.type].sizes if s.mm2 == sel.cable.mm2)
        z = Impedance(r_ohm=size.r_ohm_per_km * length / 1000, x_ohm=(size.x_ohm_per_km or 0.0) * length / 1000)
        segments[eid] = z
        return z

    by_id = {p.id: p for p in spec.panels}
    order: list[str] = []

    def visit(pid: str) -> None:
        if pid in order:
            return
        parent = by_id[pid].parent
        if parent is not None:
            visit(parent)
        order.append(pid)

    for p in spec.panels:
        visit(p.id)
    for pid in order:
        p = by_id[pid]
        if p.parent is not None and p.parent not in at:
            missing.add(pid)
            continue
        base = at[p.parent] if p.parent is not None else zs
        if p.feeder is None:
            at[pid] = base
            continue
        own = cable(pid, p.feeder.length_m)
        if own is None:
            missing.add(pid)
        else:
            at[pid] = base + own
    for c in spec.circuits:
        if c.kind == "spare":
            continue
        own = cable(c.id, c.length_m)
        if c.panel_id not in at or own is None:
            missing.add(c.id)
        else:
            at[c.id] = at[c.panel_id] + own
    ordered = {p.id: at[p.id] for p in spec.panels if p.id in at}
    ordered.update({c.id: at[c.id] for c in spec.circuits if c.id in at})
    return ScImpedances(
        method_source=METHOD_SOURCE,
        method_verified=METHOD_VERIFIED,
        source_kind=src.kind,
        source_text=src.source,
        source_verified=src.verified,
        voltage_v=spec.supply.voltage_v,
        c_max=C_MAX,
        k_t=kt,
        source=zs,
        segments=segments,
        at=ordered,
        not_calculated=sorted(missing),
    )


SEL_SOURCE = (
    "IEC 60947-2:2016, Annex A (co-ordination between circuit-breakers, selectivity limit current I_s): "
    "current selectivity shown up to the upstream instantaneous trip current, above it by manufacturer tables"
)


class FaultPoint(_R):
    id: str
    location: str
    rated_a: float | None = None
    z_ohm: float
    ik3max_ka: float
    device: str | None
    breaking_ka: float | None
    ik1min_a: float | None = None
    instant_trip_a: float | None = None


class SelPair(_R):
    upstream: str
    downstream: str
    ratio: float | None
    ik3max_ka: float
    upstream_instant_a: float | None

    @property
    def current_selective(self) -> bool | None:
        """True when the downstream fault current stays below the upstream instantaneous trip."""
        if self.upstream_instant_a is None:
            return None
        return self.ik3max_ka * 1000 <= self.upstream_instant_a


class ShortCircuitResult(_R):
    impedances: ScImpedances
    pack: str
    ik3max_ka: dict[str, float]
    points: list[FaultPoint]
    pairs: list[SelPair] = []


def ik3max_ka(z: Impedance, un_v: float) -> float:
    return C_MAX * un_v / (math.sqrt(3) * z.z_ohm) / 1000


def ik1min_a(source: Impedance, cables: Impedance, u0_v: float) -> float:
    """Minimum phase-to-protective-conductor fault current, A (formula in the module docstring)."""
    kt = 1 + 0.004 * (THETA_E_C - 20)
    loop = source + Impedance(r_ohm=2 * kt * cables.r_ohm, x_ohm=2 * cables.x_ohm)
    return C_MIN * u0_v / loop.z_ohm


def short_circuit(
    spec: Spec, selection: SelectionResult | None, main: MainDevicesResult | None, pack: DataPack | None
) -> ShortCircuitResult | None:
    """None without a supply source or a data pack."""
    if selection is None or pack is None:
        return None
    imp = impedances(spec, selection, pack)
    if imp is None:
        return None
    un = spec.supply.voltage_v
    panels = {p.id for p in spec.panels}
    ik = {eid: ik3max_ka(z, un) for eid, z in imp.at.items() if eid in panels}
    catalogue = {d.element_id: d.device for d in main.devices} if main is not None else {}
    points: list[FaultPoint] = []

    def point(eid: str, location: str | None, device_key: str | None) -> None:
        if location is None or location not in ik:
            return
        sel = selection.items.get(eid)
        device, breaking, ik1, ia, rated = None, None, None, None, None
        if device_key is not None:
            cat = pack.devices[device_key]
            device, breaking, rated = device_key, cat.breaking_ka, cat.rated_a
            series_key = sel.breaker.series if sel is not None and sel.breaker is not None else cat.series
            series_row = pack.breaker_series.get(series_key)
            if series_row is not None and series_row.instant_trip_x is not None:
                ia = series_row.instant_trip_x * cat.rated_a
        elif sel is not None and sel.breaker is not None:
            rated = sel.breaker.rated_a
            device = f"{sel.breaker.series} {sel.breaker.rated_a:g} A"
            series = pack.breaker_series[sel.breaker.series]
            breaking = series.breaking_ka
            if series.instant_trip_x is not None:
                ia = series.instant_trip_x * sel.breaker.rated_a
            if eid in imp.at and spec.supply.system.startswith("TN"):
                z = imp.at[eid]
                cables = Impedance(r_ohm=z.r_ohm - imp.source.r_ohm, x_ohm=z.x_ohm - imp.source.x_ohm)
                ik1 = ik1min_a(imp.source, cables, un / math.sqrt(3))
        if device is None:
            return
        points.append(
            FaultPoint(
                id=eid,
                location=location,
                rated_a=rated,
                z_ohm=imp.at[location].z_ohm,
                ik3max_ka=ik[location],
                device=device,
                breaking_ka=breaking,
                ik1min_a=ik1,
                instant_trip_a=ia,
            )
        )

    roots = [p for p in spec.panels if p.parent is None]
    for p in roots:
        if catalogue.get(p.id) is not None and main is not None and main.panel == p.id:
            point(p.id, p.id, catalogue[p.id])
    for p in spec.panels:
        if p.parent is not None:
            point(p.id, p.parent, catalogue.get(p.id))
    for c in spec.circuits:
        if c.kind != "spare":
            point(c.id, c.panel_id, None)
    by_id = {pt.id: pt for pt in points}
    pairs: list[SelPair] = []
    for pt in points:
        up = by_id.get(pt.location)
        if up is None or up.id == pt.id:
            continue
        ratio = up.rated_a / pt.rated_a if up.rated_a and pt.rated_a else None
        pairs.append(
            SelPair(
                upstream=up.id,
                downstream=pt.id,
                ratio=ratio,
                ik3max_ka=pt.ik3max_ka,
                upstream_instant_a=up.instant_trip_a,
            )
        )
    return ShortCircuitResult(impedances=imp, pack=pack.header.name, ik3max_ka=ik, points=points, pairs=pairs)
