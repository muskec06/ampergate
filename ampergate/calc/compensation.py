# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Reactive power compensation at the panel named in spec `compensation`.

At the bank's panel, with demand active power P (W) and power factor cos φ1 from calc:
    Q1 = P · tan φ1                     reactive demand before compensation (var)
    Q_req = P · (tan φ1 - tan φ2) - Q_existing,  cos φ2 = target power factor, Q_req >= 0
Source of the formula: A. Kaypmaz, B. Engin, "Enerji Verimliliği ve Tasarrufu açısından
Kompanzasyon ve Enerji Kalitesi Çalışmaları", EMO paper (eski.emo.org.tr/ekler/51c98a554a14c26_ek.pdf),
eq. (1.1) Q_C = P (tan φ1 - tan φ2). Not confirmed by the owner (FORMULA_VERIFIED).

Steps: from the data pack series, the combination of at most `max_steps` unit steps whose total
Q_c is the smallest one reaching Q_req; ties: fewer steps, then the larger steps first. After
compensation Q2 = Q1 - Q_existing - Q_c, cos φ2' = P / sqrt(P² + Q2²), ratio = Q2 / P · 100 %.
"""

from __future__ import annotations

import math
from itertools import combinations_with_replacement

from pydantic import BaseModel, ConfigDict

from ampergate.data.model import DataPack
from ampergate.spec.model import Spec

FORMULA_SOURCE = (
    "Kaypmaz A., Engin B., Enerji Verimliliği ve Tasarrufu açısından Kompanzasyon ve Enerji Kalitesi "
    "Çalışmaları (EMO), eq. (1.1): Q_C = P (tan φ1 - tan φ2)"
)
FORMULA_VERIFIED = False


class CompResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    panel: str
    active_w: float
    reactive_var: float
    apparent_va: float
    power_factor: float
    target_power_factor: float
    existing_var: float
    required_var: float
    series: str | None
    steps_var: list[float]
    bank_var: float
    reactive_after_var: float
    power_factor_after: float
    ratio_after_pct: float
    reached: bool
    formula_source: str = FORMULA_SOURCE
    formula_verified: bool = FORMULA_VERIFIED


def choose_steps(required: float, sizes: list[float], max_steps: int) -> list[float] | None:
    """Smallest total of at most `max_steps` unit steps that reaches `required` (var), or None."""
    if required <= 0:
        return []
    best: tuple[float, int, tuple[float, ...]] | None = None
    ordered = sorted(sizes, reverse=True)
    for n in range(1, max_steps + 1):
        for combo in combinations_with_replacement(ordered, n):
            total = sum(combo)
            if total + 1e-9 < required:
                continue
            key = (round(total, 6), n, tuple(-c for c in combo))
            if best is None or key < (best[0], best[1], tuple(-c for c in best[2])):
                best = (round(total, 6), n, combo)
    return None if best is None else list(best[2])


def compensate(spec: Spec, active_w: float, power_factor: float, pack: DataPack | None) -> CompResult | None:
    comp = spec.compensation
    if comp is None:
        return None
    q1 = active_w * math.tan(math.acos(min(power_factor, 1.0)))
    q2_target = active_w * math.tan(math.acos(comp.target_power_factor))
    existing = comp.existing_kvar * 1000
    required = max(q1 - q2_target - existing, 0.0)
    series = pack.capacitor_series.get(comp.step_series) if pack is not None and comp.step_series else None
    steps = choose_steps(required, series.step_var, series.max_steps) if series is not None else None
    bank = sum(steps) if steps is not None else 0.0
    q_after = q1 - existing - bank
    pf_after = active_w / math.hypot(active_w, q_after) if active_w > 0 else 1.0
    ratio = q_after / active_w * 100 if active_w > 0 else 0.0
    return CompResult(
        panel=comp.panel,
        active_w=active_w,
        reactive_var=q1,
        apparent_va=math.hypot(active_w, q1),
        power_factor=power_factor,
        target_power_factor=comp.target_power_factor,
        existing_var=existing,
        required_var=required,
        series=comp.step_series,
        steps_var=steps or [],
        bank_var=bank,
        reactive_after_var=q_after,
        power_factor_after=pf_after,
        ratio_after_pct=ratio,
        reached=required == 0 or steps is not None,
    )
