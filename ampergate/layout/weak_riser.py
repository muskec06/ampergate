# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Weak-current riser diagram, one sheet per system (phase 11 step 03, D-082).

Nodes: the head-end panel and every panel on a path from it down to a space with outlets. One row
per node in depth-first panel order, indented by depth; a vertical trunk under each parent with a
tick to each child. Box label: space id and outlet count (head: system kind and name); the riser
length estimate to the right. Refs are panel ids.
"""

from __future__ import annotations

from ampergate.calc.load import CalcResult
from ampergate.calc.weakcurrent import WcSystemResult
from ampergate.drawing.model import Drawing, TextContent
from ampergate.layout.tree_riser import TreeRow, tree_sheet
from ampergate.spec.model import Spec


def _rows(spec: Spec, ws: WcSystemResult) -> list[tuple[str, int]]:
    """(panel id, depth) in depth-first panel order, limited to the head and paths to spaces."""
    parent = {p.id: p.parent for p in spec.panels}
    keep = {ws.head}
    for b in ws.boxes:
        cur: str | None = b.panel
        while cur is not None and cur not in keep:
            keep.add(cur)
            cur = parent[cur]
    children: dict[str, list[str]] = {}
    for p in spec.panels:
        if p.parent is not None and p.id in keep and p.parent in keep:
            children.setdefault(p.parent, []).append(p.id)
    out: list[tuple[str, int]] = []

    def walk(pid: str, depth: int) -> None:
        out.append((pid, depth))
        for c in children.get(pid, []):
            walk(c, depth + 1)

    walk(ws.head, 0)
    return out


def layout_weak_riser(spec: Spec, calc: CalcResult, system_id: str) -> Drawing | None:
    ws = next((w for w in calc.weak_current if w.id == system_id), None)
    if ws is None:
        return None
    boxes = {b.panel: b for b in ws.boxes}
    spec_ws = next(w for w in spec.weak_current if w.id == system_id)
    parent = {p.id: p.parent for p in spec.panels}
    rows: list[TreeRow] = []
    for pid, depth in _rows(spec, ws):
        if pid == ws.head:
            label = TextContent(key=f"wc.riser.head.{ws.kind}", args={"name": spec_ws.name or ws.id, "id": pid})
        elif pid in boxes:
            label = TextContent(key="wc.riser.space", args={"id": pid, "n": boxes[pid].outlets})
        else:
            label = TextContent(key="wc.riser.junction", args={"id": pid})
        side = None
        if pid in boxes and boxes[pid].riser_m is not None and pid != ws.head:
            side = TextContent(key="wc.riser.length", args={"m": f"{boxes[pid].riser_m:g}"})
        rows.append(
            TreeRow(ref=pid, depth=depth, parent=None if pid == ws.head else parent[pid], label=label, side=side)
        )
    caption = TextContent(key="wc.riser.caption", args={"n": ws.total_outlets, "cable": ws.cable or "-"})
    name = TextContent(key=f"drawing.title.weak_riser.{ws.kind}", args={"name": spec_ws.name or ws.id})
    return tree_sheet(spec, rows, caption, name)
