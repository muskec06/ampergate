# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Row layout of panel devices on DIN rails (phase 5 step 03). Rules come from rows.yaml.

Units (a child feeder's meter + breaker pair, or one circuit breaker) are placed left to right;
a unit that does not fit in the rest of a row starts the next row. A unit wider than a row is
split over rows (meter and breaker separately). Spare modules fill free row ends. When the
rows run out, the panel is marked `overflow` (finding AG-ROW-001).
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from typing import Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.calc.modules import ModuleDevice
from ampergate.data.model import DataPack
from ampergate.spec.model import Spec

Group = Literal["feeder", "circuit-3p", "circuit-1p", "spare-circuit"]


class RowRules(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    order: list[Group]
    phase_order: list[str]
    keep_feeder_pairs: bool
    spare_fill: bool


@cache
def rules() -> RowRules:
    text = files("ampergate.layout").joinpath("rows.yaml").read_text(encoding="utf-8")
    return RowRules.model_validate(cast(object, yaml.safe_load(text)))


class Slot(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    element_id: str
    kind: Literal["meter", "breaker", "spare"]
    poles: int | None
    start: int
    modules: int


class PanelRows(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    enclosure: str
    modules_per_row: int
    rows: list[list[Slot]]
    overflow: bool


def _units(spec: Spec, calc: CalcResult, panel_id: str, devices: list[ModuleDevice]) -> list[list[ModuleDevice]]:
    r = rules()
    panel = next(p for p in spec.panels if p.id == panel_id)
    kinds = {c.id: c.kind for c in panel.circuits}
    groups: dict[str, list[list[ModuleDevice]]] = {g: [] for g in r.order}
    pending_meter: ModuleDevice | None = None
    for d in devices:
        if d.kind == "meter":
            pending_meter = d
            continue
        if d.element_id not in kinds:
            pair = [pending_meter, d] if pending_meter is not None else [d]
            groups["feeder"] += [pair] if r.keep_feeder_pairs else [[x] for x in pair]
            pending_meter = None
        elif kinds[d.element_id] == "spare":
            groups["spare-circuit"].append([d])
        elif d.poles == 3:
            groups["circuit-3p"].append([d])
        else:
            groups["circuit-1p"].append([d])

    def phase_key(unit: list[ModuleDevice]) -> int:
        ph = calc.circuits[unit[0].element_id].phase
        return r.phase_order.index(ph) if ph in r.phase_order else len(r.phase_order)

    groups["circuit-1p"].sort(key=phase_key)
    return [u for g in r.order for u in groups[g]]


def place_units(units: list[list[ModuleDevice]], width: int, spare: int, panel_id: str) -> list[list[Slot]]:
    """Rows of slots: units left to right, a unit that does not fit the rest of a row starts the
        next one (unless wider than a row); `spare` modules then fill the free places at row ends, top
    row first, and new rows after that."""
    rows: list[list[Slot]] = [[]]
    pos = 0
    for unit in units:
        size = sum(d.modules for d in unit)
        if pos + size > width and pos > 0 and size <= width:
            rows.append([])
            pos = 0
        for d in unit:
            if pos + d.modules > width and pos > 0:
                rows.append([])
                pos = 0
            rows[-1].append(Slot(element_id=d.element_id, kind=d.kind, poles=d.poles, start=pos, modules=d.modules))
            pos += d.modules
    rows = [row for row in rows if row]
    left = spare if rules().spare_fill else 0
    for row in rows:
        end = row[-1].start + row[-1].modules
        if left > 0 and end < width:
            n = min(left, width - end)
            row.append(Slot(element_id=panel_id, kind="spare", poles=None, start=end, modules=n))
            left -= n
    while left > 0:
        n = min(left, width)
        rows.append([Slot(element_id=panel_id, kind="spare", poles=None, start=0, modules=n)])
        left -= n
    return [row for row in rows if row]


def layout_rows(spec: Spec, calc: CalcResult, pack: DataPack | None) -> dict[str, PanelRows]:
    """Row layout per panel that has an enclosure; empty without module data."""
    if calc.modules is None or pack is None:
        return {}
    out: dict[str, PanelRows] = {}
    for pm in calc.modules.panels.values():
        if pm.enclosure is None:
            continue
        enc = pack.enclosures[pm.enclosure]
        units = _units(spec, calc, pm.id, pm.devices)
        rows = place_units(units, enc.modules_per_row, pm.spare_modules, pm.id)
        out[pm.id] = PanelRows(
            id=pm.id,
            enclosure=pm.enclosure,
            modules_per_row=enc.modules_per_row,
            rows=rows,
            overflow=len(rows) > enc.rows,
        )
    return out
