# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Weak-current riser diagram, one sheet per system (phase 11 step 03, D-082; by storeys D-102).

Spaces: the head-end panel and every panel on a path from it down to a space with outlets. Beside
each symbol the panel name and outlet count, on its branch the riser length estimate from the head;
a panel without outlets is a branch box. Refs are panel ids.
"""

from __future__ import annotations

from ampergate.calc.load import CalcResult
from ampergate.calc.weakcurrent import WcSystemResult
from ampergate.drawing.model import Drawing, TextContent
from ampergate.layout.parts import Label, key_label, literal_label
from ampergate.layout.tree_riser import TreeEntry, grid, tree_sheet
from ampergate.spec.model import Spec


def _panels(spec: Spec, ws: WcSystemResult) -> list[str]:
    """The head and every panel on a path from it to a space with outlets, in spec order."""
    parent = {p.id: p.parent for p in spec.panels}
    keep = {ws.head}
    for b in ws.boxes:
        cur: str | None = b.panel
        while cur is not None and cur not in keep:
            keep.add(cur)
            cur = parent[cur]
    return [p.id for p in spec.panels if p.id in keep]


def layout_weak_riser(spec: Spec, calc: CalcResult, system_id: str) -> Drawing | None:
    ws = next((w for w in calc.weak_current if w.id == system_id), None)
    if ws is None:
        return None
    g = grid()
    h, note = g.text_height, g.note_height
    boxes = {b.panel: b for b in ws.boxes}
    spec_ws = next(w for w in spec.weak_current if w.id == system_id)
    names = {p.id: p.name for p in spec.panels}
    entries: dict[str, TreeEntry] = {}
    for pid in _panels(spec, ws):
        above = [literal_label(names[pid], g.heading_height, "heading")]
        below: list[Label] = []
        feed: list[Label] = []
        box = boxes.get(pid)
        if box is not None:
            below.append(key_label("wc.riser.outlets", h, n=str(box.outlets)))
        if pid == ws.head:
            below.insert(0, key_label(f"wc.riser.head.{ws.kind}", h, name=spec_ws.name or ws.id))
            symbol = "wc-head"
        else:
            symbol = f"wc-{ws.kind}" if box is not None else "branch-box"
            if box is not None and box.riser_m is not None:
                feed.append(key_label("riser.length", h, length=f"{box.riser_m:.1f}"))
        below.append(literal_label(pid, note, "note"))
        entries[pid] = TreeEntry(symbol, above, below, feed_below=feed)
    notes = [
        TextContent(key="wc.riser.total", args={"n": str(ws.total_outlets), "cable": ws.cable or "-"}),
        TextContent(key="wc.riser.note"),
    ]
    name = TextContent(key=f"drawing.title.weak_riser.{ws.kind}", args={"name": spec_ws.name or ws.id})
    return tree_sheet(spec, ws.head, entries, notes, name)
