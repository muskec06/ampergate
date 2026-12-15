# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Voltage drop per feeder and circuit, cumulative from the root panel.

Formula (source: FORMULA_SOURCE; not yet confirmed by the owner, so FORMULA_VERIFIED is false
and every result and finding is marked unverified):

    u      = b * I_B * (L / 1000) * (R * cos(phi) + X * sin(phi))      [V]
    u_pct  = 100 * u / U_0

- b = 2 for single-phase elements (go and return conductor), 1 for three-phase elements
- I_B design current (calc/select.py: circuit current; feeder of a three-phase panel: the
  largest phase current), cos(phi) the element's power factor, sin(phi) = sqrt(1 - cos^2)
- L length in m; R, X conductor resistance and reactance in ohm/km from the data pack
  (X = 0 when the pack gives none)
- U_0 phase (line-to-neutral) voltage of the supply

Cumulative drop: panel = parent panel + own feeder (root panel: its feeder, else 0);
circuit = its panel + own drop. Elements without a length or a cable are not calculated.
"""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict

from ampergate.calc.select import SelectionResult
from ampergate.data.model import DataPack
from ampergate.spec.model import Spec

FORMULA_SOURCE = "IEC 60364-5-52:2009, Annex G (informative), voltage drop formula"
FORMULA_VERIFIED = False


class _R(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class VdItem(_R):
    id: str
    length_m: float
    b: int
    r_ohm_per_km: float
    x_ohm_per_km: float
    current_a: float
    power_factor: float
    drop_v: float
    drop_pct: float
    cumulative_pct: float


class VdResult(_R):
    formula_source: str
    formula_verified: bool
    phase_voltage_v: float
    items: dict[str, VdItem]
    not_calculated: list[str]


def voltage_drop(
    spec: Spec,
    selection: SelectionResult,
    pack: DataPack,
    power_factor: dict[str, float],
    phase_voltage_v: float,
) -> VdResult:
    """Voltage drop for every element that has a length and a selected or given cable."""
    items: dict[str, VdItem] = {}
    missing: list[str] = []
    panel_cum: dict[str, float] = {}

    def segment(eid: str, length: float | None, phases: int) -> VdItem | None:
        sel = selection.items.get(eid)
        if length is None or sel is None or sel.cable is None:
            missing.append(eid)
            return None
        size = next(s for s in pack.cable_types[sel.cable.type].sizes if s.mm2 == sel.cable.mm2)
        r = size.r_ohm_per_km
        x = size.x_ohm_per_km or 0.0
        pf = power_factor[eid]
        b = 1 if phases == 3 else 2
        u = b * sel.design_current_a * (length / 1000) * (r * pf + x * math.sqrt(max(0.0, 1 - pf * pf)))
        pct = 100 * u / phase_voltage_v
        return VdItem(
            id=eid,
            length_m=length,
            b=b,
            r_ohm_per_km=r,
            x_ohm_per_km=x,
            current_a=sel.design_current_a,
            power_factor=pf,
            drop_v=u,
            drop_pct=pct,
            cumulative_pct=pct,
        )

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
        base = panel_cum[p.parent] if p.parent is not None else 0.0
        own = 0.0
        if p.feeder is not None:
            item = segment(p.id, p.feeder.length_m, p.phases)
            if item is not None:
                own = item.drop_pct
                items[p.id] = item.model_copy(update={"cumulative_pct": base + own})
        panel_cum[p.id] = base + own
    for c in spec.circuits:
        if c.kind == "spare":
            continue
        item = segment(c.id, c.length_m, 3 if c.phase == "L123" else 1)
        if item is not None:
            items[c.id] = item.model_copy(update={"cumulative_pct": panel_cum[c.panel_id] + item.drop_pct})
    ordered = {p.id: items[p.id] for p in spec.panels if p.id in items}
    ordered.update({c.id: items[c.id] for c in spec.circuits if c.id in items})
    return VdResult(
        formula_source=FORMULA_SOURCE,
        formula_verified=FORMULA_VERIFIED,
        phase_voltage_v=phase_voltage_v,
        items=ordered,
        not_calculated=sorted(missing),
    )
