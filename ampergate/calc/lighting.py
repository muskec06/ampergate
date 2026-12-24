# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Lumen method per room (phase 4 step 02).

Room index k = L*W / (h*(L+W)), h = luminaire plane (mounting_m or height_m) minus work plane.
Number of luminaires N = ceil(E*A / (flux*UF*MF)); achieved E = N*flux*UF*MF / A.
UF is interpolated linearly in k from the data pack points and held at the end values outside
them (`uf_clamped`). The pack's UF table is for one reflectance set; a room with other
reflectances is flagged (`uf_reflectance_mismatch`) and its UF is still read from that table.

Source: the room-index form appears in the Turkish lighting literature (DergiPark article-file
963436, seen only in a search excerpt); the lumen method itself is described in standard
lighting textbooks. Neither has been read in full nor confirmed by the owner (D-043): the
formula is reported as unverified until the owner names the reference.
"""

from __future__ import annotations

import itertools
import math

from pydantic import BaseModel, ConfigDict

from ampergate.data.model import DataPack, UfTable
from ampergate.spec.model import Room, Spec

FORMULA_SOURCE = (
    "lumen method (room index, utilisation and maintenance factors); reference to be confirmed by the owner"
)
FORMULA_VERIFIED = False


class RoomResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    area_m2: float
    room_index: float
    utilisation: float
    uf_clamped: bool
    uf_reflectance_mismatch: bool
    maintenance_factor: float
    required_lux: float
    flux_lm: float
    count: int
    count_given: bool
    achieved_lux: float
    power_w: float
    power_density_w_m2: float


class LightingResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    rooms: dict[str, RoomResult]
    formula_source: str = FORMULA_SOURCE
    formula_verified: bool = FORMULA_VERIFIED


def room_index(room: Room) -> float:
    top = room.mounting_m if room.mounting_m is not None else room.height_m
    h = top - room.work_plane_m
    return room.length_m * room.width_m / (h * (room.length_m + room.width_m))


def utilisation(table: UfTable, k: float) -> tuple[float, bool]:
    """UF at room index k, linear between points; (value, clamped)."""
    pts = sorted((p[0], p[1]) for p in table.points)
    if k <= pts[0][0]:
        return pts[0][1], k < pts[0][0]
    if k >= pts[-1][0]:
        return pts[-1][1], k > pts[-1][0]
    for (k0, u0), (k1, u1) in itertools.pairwise(pts):
        if k0 <= k <= k1:
            return u0 + (u1 - u0) * (k - k0) / (k1 - k0), False
    raise AssertionError("unreachable")


def light_room(room: Room, pack: DataPack) -> RoomResult:
    lum = pack.luminaire_types[room.luminaire]
    area = room.length_m * room.width_m
    k = room_index(room)
    uf, clamped = utilisation(lum.utilisation, k)
    r = room.reflectances
    mismatch = [r.ceiling, r.wall, r.floor] != list(lum.utilisation.reflectances)
    mf = room.maintenance_factor.value
    e_req = room.required_lux.value
    per_lum = lum.flux_lm * uf * mf
    n = room.count if room.count is not None else max(1, math.ceil(round(e_req * area / per_lum, 9)))
    return RoomResult(
        id=room.id,
        area_m2=area,
        room_index=k,
        utilisation=uf,
        uf_clamped=clamped,
        uf_reflectance_mismatch=mismatch,
        maintenance_factor=mf,
        required_lux=e_req,
        flux_lm=lum.flux_lm,
        count=n,
        count_given=room.count is not None,
        achieved_lux=n * per_lum / area,
        power_w=n * lum.power_w,
        power_density_w_m2=n * lum.power_w / area,
    )


def lighting(spec: Spec, pack: DataPack | None) -> LightingResult | None:
    """Lumen-method results per room, or None without rooms or without a data pack."""
    if not spec.rooms or pack is None:
        return None
    return LightingResult(rooms={r.id: light_room(r, pack) for r in spec.rooms})
