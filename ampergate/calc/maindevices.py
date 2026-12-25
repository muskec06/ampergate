# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Main-panel devices from the catalogue section of the data pack (phase 8 step 02, D-066).

The root panel gets an incoming device for its design current (largest phase current for three
phases). Each outgoing feeder of the root panel whose selected breaker is from a moulded-case
series (pack curve "MCCB") gets a device for that breaker's rated current. The device is the
smallest catalogue `mccb` with the same number of poles and a rated current at or above the
required one (ties: device key). No device fits -> `device` None (finding AG-MCCB-001).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from ampergate.calc.load import CalcResult
    from ampergate.data.model import DataPack, Device
    from ampergate.spec.model import Spec


class MainDevice(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    element_id: str
    role: Literal["incoming", "outgoing"]
    required_a: float
    poles: int
    device: str | None
    rated_a: float | None = None
    width_mm: float | None = None
    height_mm: float | None = None
    depth_mm: float | None = None
    loss_w_per_pole: float | None = None
    largest_a: float | None = None
    """Largest catalogue rating with these poles (the limit when nothing fits)."""


class MainDevicesResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    panel: str
    pack: str
    devices: list[MainDevice]


def choose_device(devices: dict[str, Device], required_a: float, poles: int) -> tuple[str | None, float | None]:
    """(device key or None, largest rating with these poles)."""
    fits = [(d.rated_a, k) for k, d in devices.items() if d.kind == "mccb" and d.poles == poles]
    largest = max((r for r, _ in fits), default=None)
    ok = sorted((r, k) for r, k in fits if r >= required_a)
    return (ok[0][1] if ok else None), largest


def main_devices(spec: Spec, calc: CalcResult, pack: DataPack | None) -> MainDevicesResult | None:
    if pack is None or not pack.devices:
        return None
    root = next((p for p in spec.panels if p.parent is None), None)
    if root is None:
        return None
    pr = calc.panels[root.id]
    wanted: list[tuple[str, Literal["incoming", "outgoing"], float, int]] = [
        (root.id, "incoming", max(pr.phase_current_a.values()) if pr.phases == 3 else pr.current_a, pr.phases)
    ]
    sel = calc.selection
    for child in (p for p in spec.panels if p.parent == root.id):
        item = sel.items.get(child.id) if sel is not None else None
        if item is None or item.breaker is None:
            continue
        series = pack.breaker_series.get(item.breaker.series)
        if series is not None and series.curve.upper() == "MCCB":
            wanted.append((child.id, "outgoing", item.breaker.rated_a, item.phases))
    out: list[MainDevice] = []
    for element, role, required, poles in wanted:
        key, largest = choose_device(pack.devices, required, poles)
        d = pack.devices[key] if key is not None else None
        out.append(
            MainDevice(
                element_id=element,
                role=role,
                required_a=round(required, 6),
                poles=poles,
                device=key,
                rated_a=d.rated_a if d else None,
                width_mm=d.width_mm if d else None,
                height_mm=d.height_mm if d else None,
                depth_mm=d.depth_mm if d else None,
                loss_w_per_pole=d.loss_w_per_pole if d else None,
                largest_a=largest,
            )
        )
    return MainDevicesResult(panel=root.id, pack=pack.header.name, devices=out)
