# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Weak-current quantities (phase 11 step 02, D-081).

Per system and per space (panel with outlets): outlet count; estimated riser cable from the head
end to the space = sum of the feeder lengths of the panels on the path below the head down to the
space (star topology: one run per space); outlet cable = outlets x the cited allowance per outlet.
A path with a panel without a feeder length gives no riser estimate (AG-WC-001). Estimates for
quantity takeoff only: no signal level, attenuation or loop calculation.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from ampergate.spec.model import Spec


class _R(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class WcBox(_R):
    panel: str
    outlets: int
    riser_m: float | None
    outlet_cable_m: float | None


class WcSystemResult(_R):
    id: str
    kind: str
    head: str
    cable: str | None
    allowance_source: str | None
    boxes: list[WcBox]
    total_outlets: int
    riser_total_m: float | None
    outlet_cable_total_m: float | None


def weak_current(spec: Spec) -> list[WcSystemResult]:
    by_id = {p.id: p for p in spec.panels}
    out: list[WcSystemResult] = []
    for ws in spec.weak_current:
        allowance = ws.outlet_allowance_m.value if ws.outlet_allowance_m is not None else None
        boxes: list[WcBox] = []
        for pid, n in ws.outlets.items():
            riser: float | None = 0.0
            cur = pid
            while cur != ws.head:
                p = by_id[cur]
                if p.feeder is None or riser is None:
                    riser = None
                else:
                    riser += p.feeder.length_m
                assert p.parent is not None
                cur = p.parent
            boxes.append(
                WcBox(
                    panel=pid,
                    outlets=n,
                    riser_m=riser,
                    outlet_cable_m=None if allowance is None else n * allowance,
                )
            )
        risers = [b.riser_m for b in boxes]
        out.append(
            WcSystemResult(
                id=ws.id,
                kind=ws.kind,
                head=ws.head,
                cable=ws.cable,
                allowance_source=ws.outlet_allowance_m.source if ws.outlet_allowance_m is not None else None,
                boxes=boxes,
                total_outlets=sum(b.outlets for b in boxes),
                riser_total_m=None if any(r is None for r in risers) else sum(r for r in risers if r is not None),
                outlet_cable_total_m=None if allowance is None else sum(b.outlets for b in boxes) * allowance,
            )
        )
    return out
