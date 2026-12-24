# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Earth (spreading) resistance of the spec's electrodes in homogeneous soil.

Formulas from Elektrik Tesislerinde Topraklamalar Yönetmeliği (RG 21.08.2001/24500), Ek-K
(Topraklama Sistemlerinin Tasarım Esasları), read from the copy at
web.itu.edu.tr/ozverenf/documents/yonetmelik.pdf; not confirmed by the owner (FORMULA_VERIFIED):
    strip (şerit), length L:      R = rho / (pi L) ln(2L / d)
    ring (halka), D = L / pi:      R = rho / (pi^2 D) ln(2 pi D / d)
    rod (derin), length L:         R = rho / (2 pi L) ln(4L / d)
    mesh (gözlü), D = equivalent circle diameter of the area:  R = rho / (2D)
    foundation (temel): Ek-K says it can be treated as an electrode buried in soil; computed with
    the mesh formula over `area_m2` (interpretation).
    plate (levha): no formula in Ek-K; not calculated.
d: conductor diameter (`diameter_mm`); when absent, the value Ek-K assumes for its charts
(strip and ring 0.015 m, rod 0.02 m) is used and marked `d_assumed`.

Several electrodes: Ek-K gives no combination method. Reported are the bounds that hold for
any mutual coupling: the parallel value without coupling 1 / sum(1 / R_i) (lower bound) and the
smallest single resistance (upper bound of the combined value).
"""

from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, ConfigDict

from ampergate.spec.model import Electrode, Spec

FORMULA_SOURCE = "Elektrik Tesislerinde Topraklamalar Yönetmeliği (RG 21.08.2001/24500), Ek-K"
FORMULA_VERIFIED = False
ASSUMED_D_M = {"strip": 0.015, "ring": 0.015, "rod": 0.02}

Formula = Literal["strip", "ring", "rod", "mesh"]


class ElectrodeResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    type: str
    formula: Formula | None
    d_m: float | None
    d_assumed: bool
    resistance_ohm: float | None


class EarthResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    soil_resistivity_ohm_m: float | None
    soil_source: str | None
    soil_verified: bool
    electrodes: dict[str, ElectrodeResult]
    lower_bound_ohm: float | None
    best_single_ohm: float | None
    formula_source: str = FORMULA_SOURCE
    formula_verified: bool = FORMULA_VERIFIED


def electrode_resistance(e: Electrode, rho: float) -> ElectrodeResult:
    d = e.diameter_mm / 1000 if e.diameter_mm is not None else ASSUMED_D_M.get(e.type)
    assumed = e.diameter_mm is None and e.type in ASSUMED_D_M
    formula: Formula | None = None
    r: float | None = None
    if e.type == "strip" and d is not None:
        formula, r = "strip", rho / (math.pi * e.length_m) * math.log(2 * e.length_m / d)
    elif e.type == "ring" and d is not None:
        dia = e.length_m / math.pi
        formula, r = "ring", rho / (math.pi**2 * dia) * math.log(2 * math.pi * dia / d)
    elif e.type == "rod" and d is not None:
        formula, r = "rod", rho / (2 * math.pi * e.length_m) * math.log(4 * e.length_m / d)
    elif e.type == "foundation" and e.area_m2 is not None:
        dia = math.sqrt(4 * e.area_m2 / math.pi)
        formula, r = "mesh", rho / (2 * dia)
    return ElectrodeResult(
        id=e.id,
        type=e.type,
        formula=formula,
        d_m=d if formula in ("strip", "ring", "rod") else None,
        d_assumed=assumed and formula is not None,
        resistance_ohm=r,
    )


def earth_resistance(spec: Spec) -> EarthResult | None:
    """None when the spec has no electrodes; resistances None without soil resistivity."""
    electrodes = spec.earthing.electrodes
    if not electrodes:
        return None
    soil = spec.site.soil_resistivity
    if soil is None:
        items = {
            e.id: ElectrodeResult(id=e.id, type=e.type, formula=None, d_m=None, d_assumed=False, resistance_ohm=None)
            for e in electrodes
        }
        return EarthResult(
            soil_resistivity_ohm_m=None,
            soil_source=None,
            soil_verified=False,
            electrodes=items,
            lower_bound_ohm=None,
            best_single_ohm=None,
        )
    items = {e.id: electrode_resistance(e, soil.value) for e in electrodes}
    values = [i.resistance_ohm for i in items.values() if i.resistance_ohm is not None]
    return EarthResult(
        soil_resistivity_ohm_m=soil.value,
        soil_source=soil.source,
        soil_verified=soil.verified,
        electrodes=items,
        lower_bound_ohm=1 / sum(1 / v for v in values) if values else None,
        best_single_ohm=min(values) if values else None,
    )
