# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Installed power, demand power, currents and phase balance.

Formulas (U = supply.voltage_v; on a three-phase supply U is line-to-line and
the phase voltage is U / sqrt(3); on a single-phase supply U is the phase voltage):

- reactive power of a load:  Q = P * tan(arccos(pf))
- power factor of a sum:     pf = sum(P) / sqrt(sum(P)^2 + sum(Q)^2)
- single-phase current:      I = P / (U_phase * pf)       = S / U_phase
- three-phase current:       I = P / (sqrt(3) * U * pf)   = S / (sqrt(3) * U)
- phase current of a panel:  I_Lx = sqrt(P_Lx^2 + Q_Lx^2) / U_phase
- imbalance (max deviation from mean, on phase active power):
      imbalance % = max(|P_Lx - mean|) / mean * 100, mean = (P_L1 + P_L2 + P_L3) / 3

Demand: a panel with a demand factor f has demand P_d = f * installed (whole
subtree). A panel with a demand method from the rule profile uses it
(ampergate/spec/model.py DemandMethod: power bands with a minimum, or a factor
by the number of counted panels below it, applied to their installed power;
exact when the counted panels sit directly under it or under panels without a
demand rule). A panel without either has P_d = own circuits installed + sum of
child panel demands, and carries the note `no-demand-factor`. Phase powers of a
panel are scaled so that they sum to its demand.

Phase assignment: phases given in the spec are kept; L123 loads split into
thirds. In each three-phase panel the remaining single-phase loads (circuits
and single-phase child panels) are taken by demand power, largest first, ties
by id, and put on the phase with the lowest active power so far (ties L1, L2, L3).
Spare circuits carry no load and get no phase.
"""

from __future__ import annotations

import json
import math
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict

from ampergate.calc.compensation import CompResult, compensate
from ampergate.calc.earthing import EarthResult, earth_resistance
from ampergate.calc.generator import GeneratorResult, generator
from ampergate.calc.lighting import LightingResult, lighting
from ampergate.calc.lightning import LightningResult, lightning
from ampergate.calc.maindevices import MainDevicesResult, main_devices
from ampergate.calc.modules import ModulesResult, count_modules
from ampergate.calc.plumbing import PlRiserResult, plumbing
from ampergate.calc.select import SelectionResult, select
from ampergate.calc.shortcircuit import ShortCircuitResult, short_circuit
from ampergate.calc.transformer import TrResult, transformer
from ampergate.calc.vdrop import VdResult, voltage_drop
from ampergate.calc.weakcurrent import WcSystemResult, weak_current
from ampergate.data import load_pack
from ampergate.data.model import DataPack
from ampergate.spec.model import Circuit, DemandFactor, DemandMethod, Panel, Spec

PHASES: tuple[Literal["L1", "L2", "L3"], ...] = ("L1", "L2", "L3")
SinglePhase = Literal["L1", "L2", "L3"]
NOTE_NO_DEMAND_FACTOR = "no-demand-factor"
NOTE_DEMAND_NO_BAND = "demand-no-band"
NOTE_DEMAND_MINIMUM = "demand-minimum"


class _Result(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CircuitResult(_Result):
    id: str
    panel_id: str
    installed_w: float
    power_factor: float
    phase: Literal["L1", "L2", "L3", "L123"] | None
    phase_source: Literal["spec", "assigned", "panel"] | None
    current_a: float


class PanelResult(_Result):
    id: str
    parent: str | None
    phases: Literal[1, 3]
    phase: SinglePhase | None
    phase_source: Literal["assigned", "parent", "supply"] | None
    installed_w: float
    demand_w: float
    demand_factor: DemandFactor | None
    demand_rule: str | None = None
    notes: list[str]
    power_factor: float
    current_a: float
    phase_w: dict[str, float]
    phase_current_a: dict[str, float]
    imbalance_pct: float | None


class CalcResult(_Result):
    voltage_v: float
    phase_voltage_v: float
    supply_phases: Literal[1, 3]
    circuits: dict[str, CircuitResult]
    panels: dict[str, PanelResult]
    selection: SelectionResult | None = None
    voltage_drop: VdResult | None = None
    compensation: CompResult | None = None
    earthing: EarthResult | None = None
    lighting: LightingResult | None = None
    lightning: LightningResult | None = None
    modules: ModulesResult | None = None
    main_devices: MainDevicesResult | None = None
    short_circuit: ShortCircuitResult | None = None
    generator: GeneratorResult | None = None
    weak_current: list[WcSystemResult] = []
    transformer: TrResult | None = None
    plumbing: list[PlRiserResult] = []


def _q(p: float, pf: float) -> float:
    return p * math.tan(math.acos(pf))


def _pf(p: float, q: float) -> float:
    s = math.hypot(p, q)
    return p / s if s > 0 else 1.0


def _banded(method: DemandMethod, installed_w: float) -> float:
    """Sum over power bands of factor x the installed power falling in each band."""
    demand, lower = 0.0, 0.0
    for b in method.bands:
        top = installed_w if b.up_to_w is None else min(installed_w, b.up_to_w)
        if top > lower:
            demand += b.factor * (top - lower)
        if b.up_to_w is not None:
            lower = max(lower, b.up_to_w)
    return demand


def _circuit_power(c: Circuit) -> float:
    if c.power_w is not None:
        return c.power_w
    if c.count is not None and c.unit_power_w is not None:
        return c.count * c.unit_power_w
    return 0.0


class _Load:
    """Active and reactive power on each phase."""

    def __init__(self) -> None:
        self.p: dict[str, float] = dict.fromkeys(PHASES, 0.0)
        self.q: dict[str, float] = dict.fromkeys(PHASES, 0.0)

    def add(self, phase: str, p: float, q: float) -> None:
        targets: tuple[str, ...] = PHASES if phase == "L123" else (phase,)
        for ph in targets:
            self.p[ph] += p / len(targets)
            self.q[ph] += q / len(targets)

    def scale(self, k: float) -> None:
        for ph in PHASES:
            self.p[ph] *= k
            self.q[ph] *= k

    def total(self) -> tuple[float, float]:
        return sum(self.p.values()), sum(self.q.values())


def calculate(spec: Spec) -> CalcResult:
    """Compute installed and demand power, currents and phase balance for every element."""
    u = spec.supply.voltage_v
    u_ph = u / math.sqrt(3) if spec.supply.phases == 3 else u
    pf0 = spec.project.power_factor
    children: dict[str, list[Panel]] = {p.id: [] for p in spec.panels}
    for p in spec.panels:
        if p.parent is not None:
            children[p.parent].append(p)

    circuits: dict[str, CircuitResult] = {}
    panels: dict[str, PanelResult] = {}
    loads: dict[str, _Load] = {}
    installed: dict[str, float] = {}

    def single_current(p: float, q: float) -> float:
        return math.hypot(p, q) / u_ph

    def three_current(p: float, q: float) -> float:
        return math.hypot(p, q) / (math.sqrt(3) * u)

    by_id = {p.id: p for p in spec.panels}

    def _counted(panel_id: str, method: str) -> list[str]:
        """Top-most panels below `panel_id` that use demand method `method`, sorted by id."""
        out: list[str] = []
        stack = list(children[panel_id])
        while stack:
            p = stack.pop()
            if by_id[p.id].demand_method == method:
                out.append(p.id)
            else:
                stack.extend(children[p.id])
        return sorted(out)

    def visit(panel: Panel) -> None:
        for child in children[panel.id]:
            visit(child)
        load = _Load()
        own = 0.0
        pending: list[tuple[float, str, float, str]] = []  # (P, id, Q, kind)
        for c in panel.circuits:
            pw = _circuit_power(c)
            pf = c.power_factor if c.power_factor is not None else pf0
            q = _q(pw, pf)
            own += pw
            three = c.phase == "L123"
            current = three_current(pw, q) if three else single_current(pw, q)
            source: Literal["spec", "assigned", "panel"] | None = None
            if c.kind == "spare" and c.phase is None:
                source = None
            elif panel.phases == 1:
                source = "panel"
            elif c.phase is not None:
                source = "spec"
                load.add(c.phase, pw, q)
            else:
                source = "assigned"
                pending.append((pw, c.id, q, "circuit"))
            circuits[c.id] = CircuitResult(
                id=c.id,
                panel_id=panel.id,
                installed_w=pw,
                power_factor=pf,
                phase=c.phase,
                phase_source=source,
                current_a=current,
            )
            if panel.phases == 1:
                load.add("L1", pw, q)
        if panel.declared_power_w is not None:
            own += panel.declared_power_w
            load.add("L123" if panel.phases == 3 else "L1", panel.declared_power_w, _q(panel.declared_power_w, pf0))
        sub_installed = own
        for child in children[panel.id]:
            sub_installed += installed[child.id]
            cl = loads[child.id]
            if panel.phases == 1 or child.phases == 3:
                for ph in PHASES:
                    load.add("L1" if panel.phases == 1 else ph, cl.p[ph], cl.q[ph])
            else:
                cp, cq = cl.total()
                pending.append((cp, child.id, cq, "panel"))
        for pw, eid, q, kind in sorted(pending, key=lambda t: (-t[0], t[1])):
            ph = min(PHASES, key=lambda x: (load.p[x], PHASES.index(x)))
            load.add(ph, pw, q)
            if kind == "circuit":
                circuits[eid] = circuits[eid].model_copy(update={"phase": ph})
            else:
                panels[eid] = panels[eid].model_copy(update={"phase": ph, "phase_source": "assigned"})
        raw_p, _ = load.total()
        notes: list[str] = []
        method = spec.demand_methods.get(panel.demand_method) if panel.demand_method is not None else None
        if panel.demand_factor is not None:
            demand = panel.demand_factor.value * sub_installed
        elif method is not None and method.kind == "bands":
            demand = _banded(method, sub_installed)
            if method.min_demand_w is not None and demand < method.min_demand_w:
                demand = method.min_demand_w
                notes.append(NOTE_DEMAND_MINIMUM)
        elif method is not None:
            counted = _counted(panel.id, method.counts or "")
            n = len(counted)
            band = next(
                (b for b in method.count_bands if b.from_count <= n and (b.to_count is None or n <= b.to_count)), None
            )
            if band is None:
                demand = raw_p
                notes.append(NOTE_DEMAND_NO_BAND)
            else:
                counted_demand = sum(panels[c].demand_w for c in counted)
                demand = raw_p - counted_demand + band.factor * sum(installed[c] for c in counted)
        else:
            demand = raw_p
            notes.append(NOTE_NO_DEMAND_FACTOR)
        if raw_p > 0 and demand != raw_p:
            load.scale(demand / raw_p)
        p_tot, q_tot = load.total()
        installed[panel.id] = sub_installed
        loads[panel.id] = load
        if panel.phases == 3:
            mean = p_tot / 3
            imbalance = max(abs(load.p[ph] - mean) for ph in PHASES) / mean * 100 if mean > 0 else 0.0
            phase_w = dict(load.p)
            phase_current = {ph: single_current(load.p[ph], load.q[ph]) for ph in PHASES}
            current = three_current(p_tot, q_tot)
        else:
            imbalance = None
            phase_w = {}
            phase_current = {}
            current = single_current(p_tot, q_tot)
        root = panel.parent is None
        panels[panel.id] = PanelResult(
            id=panel.id,
            parent=panel.parent,
            phases=panel.phases,
            phase="L1" if root and panel.phases == 1 else None,
            phase_source="supply" if root and panel.phases == 1 else None,
            installed_w=sub_installed,
            demand_w=demand,
            demand_factor=panel.demand_factor,
            demand_rule=method.id if method is not None and panel.demand_factor is None else None,
            notes=notes,
            power_factor=_pf(p_tot, q_tot),
            current_a=current,
            phase_w=phase_w,
            phase_current_a=phase_current,
            imbalance_pct=imbalance,
        )

    root = next(p for p in spec.panels if p.parent is None)
    visit(root)
    # Resolve absolute phases top-down: single-phase panels inherit from a single-phase parent.
    for p in spec.panels:
        res = panels[p.id]
        if p.phases == 1 and res.phase is None and p.parent is not None:
            panels[p.id] = res.model_copy(update={"phase": panels[p.parent].phase, "phase_source": "parent"})
    for c in spec.circuits:
        pr = panels[c.panel_id]
        if pr.phases == 1 and circuits[c.id].phase_source == "panel":
            circuits[c.id] = circuits[c.id].model_copy(update={"phase": pr.phase})
    selection = None
    vd = None
    pack = load_pack(spec.project.data_pack) if spec.project.data_pack is not None else None
    if pack is not None:
        design = {cid: c.current_a for cid, c in circuits.items()}
        for pid, pr in panels.items():
            design[pid] = max(pr.phase_current_a.values()) if pr.phases == 3 else pr.current_a
        selection = select(spec, design, pack)
        if selection is not None:
            pfs = {cid: c.power_factor for cid, c in circuits.items()} | {
                pid: p.power_factor for pid, p in panels.items()
            }
            vd = voltage_drop(spec, selection, pack, pfs, u_ph)
    result = CalcResult(
        voltage_v=u,
        phase_voltage_v=u_ph,
        supply_phases=spec.supply.phases,
        circuits={c.id: circuits[c.id] for c in spec.circuits},
        panels={p.id: panels[p.id] for p in spec.panels},
        selection=selection,
        voltage_drop=vd,
        compensation=_compensation(spec, panels, pack),
        earthing=earth_resistance(spec),
        lighting=lighting(spec, pack),
        lightning=lightning(spec),
    )
    result = result.model_copy(update={"modules": count_modules(spec, result, pack)})
    result = result.model_copy(update={"main_devices": main_devices(spec, result, pack)})
    result = result.model_copy(update={"short_circuit": short_circuit(spec, selection, result.main_devices, pack)})
    result = result.model_copy(update={"generator": generator(spec, result.panels, result.circuits, pack)})
    result = result.model_copy(update={"weak_current": weak_current(spec), "plumbing": plumbing(spec, pack)})
    return result.model_copy(update={"transformer": transformer(spec, result.panels, result.main_devices)})


def _compensation(spec: Spec, panels: dict[str, PanelResult], pack: DataPack | None) -> CompResult | None:
    if spec.compensation is None:
        return None
    pr = panels[spec.compensation.panel]
    return compensate(spec, pr.demand_w, pr.power_factor, pack)


def _round(value: object, key: str = "") -> object:
    """Round floats by the unit in their key; dicts under a `_w`/`_a` key use the parent key."""
    if isinstance(value, dict):
        mapping = cast(dict[str, object], value)
        keep = key.endswith(("_w", "_a"))
        return {k: _round(v, key if keep else k) for k, v in mapping.items()}
    if isinstance(value, list):
        return [_round(v, key) for v in cast(list[object], value)]
    if isinstance(value, float):
        if key.endswith("_w"):
            return round(value)
        if key.endswith(("_a", "_v", "_pct")):
            return round(value, 2)
        return round(value, 3)
    return value


def to_json(result: CalcResult) -> str:
    """Serialise with sorted keys; W rounded to 0 decimals, A/V/% to 0.01, other numbers to 0.001."""
    data = _round(result.model_dump(mode="json"))
    return json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
