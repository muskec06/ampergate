# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""DIN-rail module count per panel (phase 5 step 01).

A panel holds one outgoing breaker per circuit (spare circuits included) and per child panel
feeder, sized by its poles (the selection's phases, else the circuit or child panel phases),
plus the meter of each child feeder that names one (meter and breaker sit at the feeder's
origin). Widths come from the data pack's `device_modules`; spare modules = ceil(modules * spare % / 100)
with the cited spare limit. Enclosure (step 02): the spec's fixed one, else the smallest pack
enclosure holding modules plus spare (`choose_enclosure`).
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from ampergate.calc.load import CalcResult
    from ampergate.data.model import DataPack, DeviceModules
    from ampergate.spec.model import Spec


class ModuleDevice(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    element_id: str
    kind: Literal["meter", "breaker"]
    poles: int | None
    modules: int


class PanelModules(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    devices: list[ModuleDevice]
    modules: int
    spare_pct: float | None
    spare_modules: int
    total_modules: int
    enclosure: str | None
    enclosure_given: bool
    capacity: int | None


class ModulesResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    pack: str
    panels: dict[str, PanelModules]


def _breaker(eid: str, poles: int, widths: DeviceModules) -> ModuleDevice:
    return ModuleDevice(element_id=eid, kind="breaker", poles=poles, modules=widths.breaker[str(poles)])


def choose_enclosure(modules: int, pack: DataPack) -> str | None:
    """Smallest enclosure (rows x modules per row) holding `modules`; ties: fewer rows, then key."""
    fits = [
        (e.rows * e.modules_per_row, e.rows, key)
        for key, e in pack.enclosures.items()
        if e.rows * e.modules_per_row >= modules
    ]
    return min(fits)[2] if fits else None


def count_modules(spec: Spec, calc: CalcResult, pack: DataPack | None) -> ModulesResult | None:
    if pack is None or pack.device_modules is None:
        return None
    widths = pack.device_modules
    sel = calc.selection.items if calc.selection is not None else {}
    spare = spec.limits.panel_spare_pct
    panels: dict[str, PanelModules] = {}
    for p in spec.panels:
        devices: list[ModuleDevice] = []
        for c in p.circuits:
            res = calc.circuits[c.id]
            poles = sel[c.id].phases if c.id in sel else (3 if res.phase == "L123" else 1)
            devices.append(_breaker(c.id, poles, widths))
        for child in spec.panels:
            if child.parent != p.id:
                continue
            meter = child.feeder.meter if child.feeder is not None else None
            if meter is not None and meter.kind != "none":
                eid = meter.id or child.id
                devices.append(ModuleDevice(element_id=eid, kind="meter", poles=None, modules=widths.meter[meter.kind]))
            poles = sel[child.id].phases if child.id in sel else calc.panels[child.id].phases
            devices.append(_breaker(child.id, poles, widths))
        n = sum(d.modules for d in devices)
        pct = spare.value if spare is not None else None
        extra = math.ceil(round(n * pct / 100, 9)) if pct is not None else 0
        given = p.enclosure is not None
        key = p.enclosure if given else choose_enclosure(n + extra, pack)
        cap = None
        if key is not None:
            enc = pack.enclosures[key]
            cap = enc.rows * enc.modules_per_row
        panels[p.id] = PanelModules(
            id=p.id,
            devices=devices,
            modules=n,
            spare_pct=pct,
            spare_modules=extra,
            total_modules=n + extra,
            enclosure=key,
            enclosure_given=given,
            capacity=cap,
        )
    return ModulesResult(pack=pack.header.name, panels=panels)
