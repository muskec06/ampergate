# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Standby generator sizing (phase 10, D-076).

Backed load: each backed panel with its demand (calc panel demand_w, which already holds its
subtree) and its power factor; a backed panel below another backed panel, and a backed circuit
inside a backed panel's subtree, are counted once (through the upper panel). Extra circuits enter
with their installed power and power factor.

    S_req = sum(P_i / cos(phi_i)) / 1000 / d      [kVA]      P_req = sum(P_i) / 1000 / d   [kW]

with d the site derating (spec, cited; 1 when absent). Chosen set: smallest rated_kva at or above
S_req whose rated_kva x rated_power_factor is at or above P_req (ties: key). None fits -> AG-GEN-001.

Largest motor start (step 03): among motor circuits in the backed subtrees and the backed circuits,
the one with the largest running apparent power S_m = P / cos(phi). With k the spec's
motor_start_multiple (cited), the load while it starts is

    S_start = (sum(S_i) - S_m + k * S_m) / 1000 / d      [kVA]

compared with the chosen set's motor_start_kva at its stated voltage dip (catalogue). Without k or
without the catalogue value the check is not run.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from ampergate.calc.load import CircuitResult, PanelResult
    from ampergate.data.model import DataPack
    from ampergate.spec.model import Spec


class _R(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class BackedLoad(_R):
    id: str
    kind: Literal["panel", "circuit"]
    power_w: float
    power_factor: float
    apparent_va: float


class GeneratorResult(_R):
    id: str
    pack: str
    loads: list[BackedLoad]
    derating: float
    derating_source: str | None
    required_kva: float
    required_kw: float
    chosen: str | None
    rated_kva: float | None
    largest_kva: float | None
    motor: str | None = None
    motor_running_kva: float | None = None
    start_load_kva: float | None = None
    set_motor_start_kva: float | None = None
    set_dip_pct: float | None = None
    multiple: float | None = None
    multiple_source: str | None = None


def _ancestors(pid: str, parent: dict[str, str | None]) -> list[str]:
    out: list[str] = []
    cur = parent.get(pid)
    while cur is not None:
        out.append(cur)
        cur = parent.get(cur)
    return out


def generator(
    spec: Spec, panels: dict[str, PanelResult], circuits: dict[str, CircuitResult], pack: DataPack | None
) -> GeneratorResult | None:
    """None when the spec has no generator or there is no data pack."""
    gen = spec.generator
    if gen is None or pack is None:
        return None
    parent = {p.id: p.parent for p in spec.panels}
    spec_kind = {c.id: c.kind for c in spec.circuits}
    backed = set(gen.panels)
    loads: list[BackedLoad] = []
    for pid in gen.panels:
        if backed & set(_ancestors(pid, parent)):
            continue
        pr = panels[pid]
        loads.append(
            BackedLoad(
                id=pid,
                kind="panel",
                power_w=pr.demand_w,
                power_factor=pr.power_factor,
                apparent_va=pr.demand_w / pr.power_factor,
            )
        )
    for cid in gen.circuits:
        cr = circuits[cid]
        if cr.panel_id in backed or backed & set(_ancestors(cr.panel_id, parent)):
            continue
        loads.append(
            BackedLoad(
                id=cid,
                kind="circuit",
                power_w=cr.installed_w,
                power_factor=cr.power_factor,
                apparent_va=cr.installed_w / cr.power_factor,
            )
        )
    d = gen.derating.value if gen.derating is not None else 1.0
    s_req = sum(x.apparent_va for x in loads) / 1000 / d
    p_req = sum(x.power_w for x in loads) / 1000 / d
    fits = sorted(
        (g.rated_kva, key)
        for key, g in pack.generator_sets.items()
        if g.rated_kva >= s_req and g.rated_kva * g.rated_power_factor >= p_req
    )
    chosen = fits[0][1] if fits else None
    largest = max((g.rated_kva for g in pack.generator_sets.values()), default=None)
    covered = {pid for pid in parent if pid in backed or backed & set(_ancestors(pid, parent))}
    motors = sorted(
        (cr.installed_w / cr.power_factor, cid)
        for cid, cr in circuits.items()
        if spec_kind.get(cid) == "motor" and (cr.panel_id in covered or cid in gen.circuits)
    )
    motor, s_m, start, multiple = None, None, None, None
    if motors:
        s_m, motor = max(motors, key=lambda m: (m[0], m[1]))
        if gen.motor_start_multiple is not None:
            multiple = gen.motor_start_multiple.value
            total = sum(x.apparent_va for x in loads)
            start = (total - s_m + multiple * s_m) / 1000 / d
    chosen_set = pack.generator_sets[chosen] if chosen else None
    return GeneratorResult(
        id=gen.id,
        pack=pack.header.name,
        loads=loads,
        derating=d,
        derating_source=gen.derating.source if gen.derating is not None else None,
        required_kva=s_req,
        required_kw=p_req,
        chosen=chosen,
        rated_kva=pack.generator_sets[chosen].rated_kva if chosen else None,
        largest_kva=largest,
        motor=motor,
        motor_running_kva=None if s_m is None else s_m / 1000,
        start_load_kva=start,
        set_motor_start_kva=chosen_set.motor_start_kva if chosen_set else None,
        set_dip_pct=chosen_set.dip_pct if chosen_set else None,
        multiple=multiple,
        multiple_source=gen.motor_start_multiple.source if gen.motor_start_multiple is not None else None,
    )
