# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Plumbing riser diagram, one sheet per riser (phase 13 step 03, D-090).

Rows are the riser segments from calc (head first, depth-first, indented by depth) on the shared
tree riser sheet. Box label: segment panel id, its fixture count and cumulative units (head: riser
kind and name); pipe size DN from the data pack steps to the right. Refs are panel ids.
"""

from __future__ import annotations

from ampergate.calc.load import CalcResult
from ampergate.drawing.model import Drawing, TextContent
from ampergate.layout.tree_riser import TreeRow, tree_sheet
from ampergate.spec.model import Spec


def _units(u: float) -> str:
    return f"{u:g}"


def layout_plumbing_riser(spec: Spec, calc: CalcResult, riser_id: str) -> Drawing | None:
    r = next((x for x in calc.plumbing if x.id == riser_id), None)
    if r is None:
        return None
    parent = {p.id: p.parent for p in spec.panels}
    rows: list[TreeRow] = []
    for seg in r.segments:
        if seg.panel == r.head:
            args: dict[str, str | int] = {"id": seg.panel, "u": _units(seg.units)}
            label = (
                TextContent(key="pl.riser.head", args={"name": r.name, **args})
                if r.name
                else TextContent(key=f"pl.riser.head.{r.kind}", args=args)
            )
        else:
            label = TextContent(
                key="pl.riser.segment",
                args={"id": seg.panel, "n": sum(seg.fixtures.values()), "u": _units(seg.units)},
            )
        side = (
            TextContent(key="pl.riser.no_dn") if seg.dn is None else TextContent(key="pl.riser.dn", args={"dn": seg.dn})
        )
        rows.append(
            TreeRow(
                ref=seg.panel,
                depth=seg.depth,
                parent=None if seg.panel == r.head else parent[seg.panel],
                label=label,
                side=side,
            )
        )
    state = "verified" if r.pack_verified else "unverified"
    caption = TextContent(
        key=f"pl.riser.caption.{state}",
        args={"n": r.total_fixtures, "u": _units(r.total_units), "pack": r.pack},
    )
    name = TextContent(key=f"drawing.title.plumbing.{r.kind}", args={"name": r.name or r.id})
    return tree_sheet(spec, rows, caption, name)
