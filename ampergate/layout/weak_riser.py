# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Weak-current riser diagram, one sheet per system (phase 11 step 03, D-082).

Nodes: the head-end panel and every panel on a path from it down to a space with outlets. One row
per node in depth-first panel order, indented by depth; a vertical trunk under each parent with a
tick to each child. Box label: space id and outlet count (head: system kind and name); the riser
length estimate to the right. Refs are panel ids.
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.calc.weakcurrent import WcSystemResult
from ampergate.drawing.model import Anchor, Drawing, Item, Line, Rect, Sheet, Text, TextContent
from ampergate.drawing.textwidth import box_width
from ampergate.layout.template import block_height, fit_sheet, load_template, title_block
from ampergate.rules.builtin import spec_hash
from ampergate.spec.model import Spec


class WrGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    row_pitch: float
    box_w: float
    box_h: float
    indent: float
    trunk_offset: float
    length_gap: float
    margin: float
    frame_inset: float
    text_height: float
    label_h: float
    title_gap: float
    block_gap: float


@cache
def grid() -> WrGrid:
    text = files("ampergate.layout").joinpath("weak_riser.yaml").read_text(encoding="utf-8")
    return WrGrid.model_validate(cast(object, yaml.safe_load(text)))


def _text(ref: str, x: float, y: float, h: float, content: TextContent, anchor: Anchor = "mc") -> Text:
    assert content.key is not None
    return Text(
        ref=ref,
        role="label",
        x=x,
        y=y,
        anchor=anchor,
        height=h,
        box_w=box_width(content.key, h, **content.args),
        content=content,
    )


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
    g = grid()
    rows = _rows(spec, ws)
    boxes = {b.panel: b for b in ws.boxes}
    depth_max = max(d for _, d in rows)
    body_w = depth_max * g.indent + g.box_w + 40
    body_h = len(rows) * g.row_pitch
    tpl = load_template(spec.project.template)
    th = g.text_height
    x0 = g.margin + 20
    y0 = g.margin + block_height(tpl) + g.block_gap
    width, height = fit_sheet(
        tpl,
        max(x0 + body_w + g.margin, tpl.title_block.width + 2 * g.margin),
        y0 + body_h + g.title_gap + 3 * th + g.margin,
    )
    top = y0 + body_h
    items: list[Item] = []
    pos: dict[str, tuple[float, float]] = {}
    spec_ws = next(w for w in spec.weak_current if w.id == system_id)
    parent = {p.id: p.parent for p in spec.panels}
    for i, (pid, depth) in enumerate(rows):
        x = x0 + depth * g.indent
        y = top - (i + 1) * g.row_pitch + (g.row_pitch - g.box_h) / 2
        pos[pid] = (x, y)
        items.append(Rect(ref=pid, role="device", x=x, y=y, w=g.box_w, h=g.box_h))
        if pid == ws.head:
            label = TextContent(key=f"wc.riser.head.{ws.kind}", args={"name": spec_ws.name or ws.id, "id": pid})
        elif pid in boxes:
            label = TextContent(key="wc.riser.space", args={"id": pid, "n": boxes[pid].outlets})
        else:
            label = TextContent(key="wc.riser.junction", args={"id": pid})
        items.append(_text(pid, x + g.box_w / 2, y + g.box_h / 2, g.label_h, label))
        if pid in boxes and boxes[pid].riser_m is not None and pid != ws.head:
            length = TextContent(key="wc.riser.length", args={"m": f"{boxes[pid].riser_m:g}"})
            items.append(_text(pid, x + g.box_w + g.length_gap, y + g.box_h / 2, g.label_h, length, anchor="ml"))
        up = parent[pid]
        if pid != ws.head and up is not None:
            px, py = pos[up]
            tx = px + g.trunk_offset
            mid = y + g.box_h / 2
            items += [
                Line(ref=pid, role="wire", x1=tx, y1=py, x2=tx, y2=mid),
                Line(ref=pid, role="wire", x1=tx, y1=mid, x2=x, y2=mid),
            ]
    caption = TextContent(
        key="wc.riser.caption",
        args={"n": ws.total_outlets, "cable": ws.cable or "-"},
    )
    items.append(_text(ws.head, x0, top + g.title_gap, th, caption, anchor="bl"))
    fi = g.frame_inset
    items.append(Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi))
    name = TextContent(key=f"drawing.title.weak_riser.{ws.kind}", args={"name": spec_ws.name or ws.id})
    filled = {
        "title": name,
        "scale": TextContent(key="tb.scale.none"),
        "sheet": TextContent(key="tb.sheet_of", args={"page": "1", "pages": "1"}),
    }
    items += title_block(spec, tpl, (width - fi, fi), filled, spec_hash(spec)[:12])
    title = {"drawing": name, "project": TextContent(literal=spec.project.name)}
    return Drawing(spec_hash=spec_hash(spec), sheet=Sheet(width=width, height=height, title=title), items=items)
