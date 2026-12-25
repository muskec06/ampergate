# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Plumbing riser diagram, one sheet per riser (phase 13 step 03, D-090; by storeys D-102).

Spaces are the riser segments from calc. Beside each symbol the panel name, its fixture count and
cumulative units; on its branch the pipe size DN from the data pack steps. Refs are panel ids.
"""

from __future__ import annotations

from ampergate.calc.load import CalcResult
from ampergate.drawing.model import Drawing, TextContent
from ampergate.layout.parts import key_label, literal_label
from ampergate.layout.tree_riser import TreeEntry, grid, tree_sheet
from ampergate.spec.model import Spec


def layout_plumbing_riser(spec: Spec, calc: CalcResult, riser_id: str) -> Drawing | None:
    r = next((x for x in calc.plumbing if x.id == riser_id), None)
    if r is None:
        return None
    g = grid()
    h, note = g.text_height, g.note_height
    names = {p.id: p.name for p in spec.panels}
    entries: dict[str, TreeEntry] = {}
    for seg in r.segments:
        pid, count = seg.panel, sum(seg.fixtures.values())
        dn = key_label("pl.riser.no_dn", h) if seg.dn is None else key_label("pl.riser.dn", h, dn=str(seg.dn))
        above = [literal_label(names[pid], g.heading_height, "heading")]
        below = [key_label("pl.riser.fixtures", h, n=str(count), u=f"{seg.units:g}")]
        if pid == r.head:
            below = [key_label("pl.riser.head", h, u=f"{seg.units:g}"), dn, *(below if count else [])]
            symbol = "pl-head"
        else:
            symbol = f"pl-{r.service}" if count else "branch-box"
        below.append(literal_label(pid, note, "note"))
        entries[pid] = TreeEntry(symbol, above, below, feed_above=[] if pid == r.head else [dn])
    state = "verified" if r.pack_verified else "unverified"
    notes = [
        TextContent(key="pl.riser.total", args={"n": str(r.total_fixtures), "u": f"{r.total_units:g}"}),
        TextContent(key=f"pl.riser.pack.{state}", args={"pack": r.pack}),
    ]
    name = TextContent(key=f"drawing.title.plumbing.{r.kind}", args={"name": r.name or r.id})
    return tree_sheet(spec, r.head, entries, notes, name)
