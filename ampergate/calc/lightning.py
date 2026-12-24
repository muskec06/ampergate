# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Lightning protection quantities for a box-shaped building (phase 4 step 03, D-052).

Pure geometry on the engineer's cited values, no regulation formula:
- perimeter P = 2 (L + W)
- required down conductors = max(least count, ceil(P / largest mean spacing))
- roof mesh: lines along the length = ceil(W / mesh) + 1, lines along the width =
  ceil(L / mesh) + 1, each spanning the roof; roof conductor length = n_l * L + n_w * W
- down-conductor length = count * height; mean spacing achieved = P / count
"""

from __future__ import annotations

import math

from pydantic import BaseModel, ConfigDict

from ampergate.spec.model import Spec


class LightningResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    protection_level: str
    perimeter_m: float
    required_down: int
    designed_down: int
    down_given: bool
    mean_spacing_m: float
    mesh_m: float
    mesh_given: bool
    lines_along_length: int
    lines_along_width: int
    roof_conductor_m: float
    down_conductor_m: float


def _ceil(x: float) -> int:
    return math.ceil(round(x, 9))


def lightning(spec: Spec) -> LightningResult | None:
    lp = spec.lightning
    if lp is None:
        return None
    perimeter = 2 * (lp.length_m + lp.width_m)
    required = max(lp.min_down_conductors.value, _ceil(perimeter / lp.max_down_spacing_m.value))
    down = lp.down_conductors if lp.down_conductors is not None else required
    mesh = lp.mesh_m if lp.mesh_m is not None else lp.max_mesh_m.value
    n_l = _ceil(lp.width_m / mesh) + 1
    n_w = _ceil(lp.length_m / mesh) + 1
    return LightningResult(
        protection_level=lp.protection_level,
        perimeter_m=perimeter,
        required_down=required,
        designed_down=down,
        down_given=lp.down_conductors is not None,
        mean_spacing_m=perimeter / down,
        mesh_m=mesh,
        mesh_given=lp.mesh_m is not None,
        lines_along_length=n_l,
        lines_along_width=n_w,
        roof_conductor_m=n_l * lp.length_m + n_w * lp.width_m,
        down_conductor_m=down * lp.height_m,
    )
