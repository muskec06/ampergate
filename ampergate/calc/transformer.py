# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Transformer loading (phase 12 step 02, D-085).

    S = P_demand,root / cos(phi)_root      loading % = 100 S / S_n      I_n = S_n / (sqrt(3) U)

P_demand,root and cos(phi) from the root panel's calculated demand; S_n from supply.source (kind
transformer); U the supply voltage. The main incoming device rating (phase 8 catalogue choice, or
the root panel's own breaker) is reported against I_n. No losses, ambient derating or parallel
operation.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from ampergate.calc.load import PanelResult
    from ampergate.calc.maindevices import MainDevicesResult
    from ampergate.spec.model import Spec


class TrResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    substation: str
    root: str
    sn_kva: float
    uk_pct: float
    vector_group: str | None
    primary_kv: float
    demand_kva: float
    loading_pct: float
    in_lv_a: float
    incoming_device: str | None
    incoming_rated_a: float | None


def transformer(spec: Spec, panels: dict[str, PanelResult], main: MainDevicesResult | None) -> TrResult | None:
    sub = spec.substation
    src = spec.supply.source
    if sub is None or src is None or src.sn_kva is None or src.uk_pct is None:
        return None
    root = next(p.id for p in spec.panels if p.parent is None)
    pr = panels[root]
    s_kva = pr.demand_w / pr.power_factor / 1000
    device, rated = None, None
    if main is not None and main.devices and main.devices[0].element_id == root:
        device, rated = main.devices[0].device, main.devices[0].rated_a
    return TrResult(
        id=sub.transformer.id,
        substation=sub.id,
        root=root,
        sn_kva=src.sn_kva,
        uk_pct=src.uk_pct,
        vector_group=sub.transformer.vector_group,
        primary_kv=sub.primary_kv,
        demand_kva=s_kva,
        loading_pct=100 * s_kva / src.sn_kva,
        in_lv_a=src.sn_kva * 1000 / (math.sqrt(3) * spec.supply.voltage_v),
        incoming_device=device,
        incoming_rated_a=rated,
    )
