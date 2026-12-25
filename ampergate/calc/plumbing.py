# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Plumbing riser units and pipe size (phase 13 step 02, D-089).

Segment = a panel on the paths from the spaces with fixtures back to the riser head (the head
included). Units of a segment = its own fixtures' units plus every segment below it in the riser;
supply units for cold and hot water, drainage units for drainage (data pack fixture_types). Pipe
size = the smallest pack pipe step whose max_units covers the segment units; none -> AG-PL-001. No
simultaneity formula, velocity or pressure: the pack steps carry whatever the source behind them
assumes.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from ampergate.data.model import DataPack, PlumbingTables
    from ampergate.spec.model import PlumbingRiserX, Spec


class PlSegment(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    panel: str
    depth: int
    fixtures: dict[str, int]
    own_units: float
    units: float
    dn: int | None


class PlRiserResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    kind: Literal["cold-water", "hot-water", "drainage"]
    name: str | None
    head: str
    service: Literal["supply", "drainage"]
    segments: list[PlSegment]
    total_fixtures: int
    total_units: float
    largest_step_units: float | None
    pack: str
    pack_verified: bool
    step_source: str | None


def _segments(spec: Spec, riser: PlumbingRiserX, tables: PlumbingTables, service: str) -> list[PlSegment]:
    """Depth-first segments from the head; units summed upwards."""
    parent = {p.id: p.parent for p in spec.panels}
    steps = tables.pipe_steps.get("drainage" if service == "drainage" else "supply", [])
    ft = tables.fixture_types

    def units(counts: dict[str, int]) -> float:
        return sum(n * (ft[k].supply_units if service == "supply" else ft[k].drainage_units) for k, n in counts.items())

    keep = {riser.head}
    for pid in riser.fixtures:
        cur: str | None = pid
        while cur is not None and cur not in keep:
            keep.add(cur)
            cur = parent[cur]
    children: dict[str, list[str]] = {}
    for p in spec.panels:
        if p.parent is not None and p.id in keep and p.parent in keep and p.id != riser.head:
            children.setdefault(p.parent, []).append(p.id)
    segments: list[PlSegment] = []

    def walk(pid: str, depth: int) -> float:
        own = riser.fixtures.get(pid, {})
        at = len(segments)
        segments.append(PlSegment(panel=pid, depth=depth, fixtures=own, own_units=0, units=0, dn=None))
        total = units(own) + sum(walk(c, depth + 1) for c in children.get(pid, []))
        dn = next((s.dn for s in steps if s.max_units >= total), None)
        segments[at] = PlSegment(panel=pid, depth=depth, fixtures=own, own_units=units(own), units=total, dn=dn)
        return total

    walk(riser.head, 0)
    return segments


def plumbing(spec: Spec, pack: DataPack | None) -> list[PlRiserResult]:
    if pack is None or pack.plumbing is None:
        return []
    tables = pack.plumbing
    out: list[PlRiserResult] = []
    for r in spec.plumbing:
        service: Literal["supply", "drainage"] = "drainage" if r.kind == "drainage" else "supply"
        steps = tables.pipe_steps.get(service, [])
        segments = _segments(spec, r, tables, service)
        out.append(
            PlRiserResult(
                id=r.id,
                kind=r.kind,
                name=r.name,
                head=r.head,
                service=service,
                segments=segments,
                total_fixtures=sum(sum(c.values()) for c in r.fixtures.values()),
                total_units=segments[0].units,
                largest_step_units=steps[-1].max_units if steps else None,
                pack=pack.header.name,
                pack_verified=pack.header.verified
                and all(s.verified for s in steps)
                and all(tables.fixture_types[k].verified for c in r.fixtures.values() for k in c),
                step_source=steps[0].source if steps else None,
            )
        )
    return out
