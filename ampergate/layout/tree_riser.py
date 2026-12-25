# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Tree riser sheet shared by weak-current (D-082) and plumbing (D-090) risers.

One row per node in the given (depth-first) order, indented by depth; a vertical trunk under each
parent with a tick to each child. Box label inside, an optional side label to the right, a caption
above and the title block. Sizes from tree_riser.yaml.
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.drawing.model import Anchor, Drawing, Item, Line, Rect, Sheet, Text, TextContent
from ampergate.drawing.textwidth import box_width
from ampergate.layout.template import block_height, fit_sheet, load_template, title_block
from ampergate.rules.builtin import spec_hash
from ampergate.spec.model import Spec


class TreeGrid(BaseModel):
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


class TreeRow(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    ref: str
    depth: int
    parent: str | None  # None for the head row
    label: TextContent
    side: TextContent | None = None


@cache
def grid() -> TreeGrid:
    text = files("ampergate.layout").joinpath("tree_riser.yaml").read_text(encoding="utf-8")
    return TreeGrid.model_validate(cast(object, yaml.safe_load(text)))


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


def tree_sheet(spec: Spec, rows: list[TreeRow], caption: TextContent, name: TextContent) -> Drawing:
    g = grid()
    depth_max = max(r.depth for r in rows)
    body_w = depth_max * g.indent + g.box_w + 40
    body_h = len(rows) * g.row_pitch
    tpl = load_template(spec.project.template)
    th = g.text_height
    x0 = g.margin + 20
    y0 = g.margin + block_height(spec, tpl) + g.block_gap
    width, height = fit_sheet(
        tpl,
        max(x0 + body_w + g.margin, tpl.title_block.width + 2 * g.margin),
        y0 + body_h + g.title_gap + 3 * th + g.margin,
    )
    top = y0 + body_h
    items: list[Item] = []
    pos: dict[str, tuple[float, float]] = {}
    for i, row in enumerate(rows):
        x = x0 + row.depth * g.indent
        y = top - (i + 1) * g.row_pitch + (g.row_pitch - g.box_h) / 2
        pos[row.ref] = (x, y)
        items.append(Rect(ref=row.ref, role="device", x=x, y=y, w=g.box_w, h=g.box_h))
        items.append(_text(row.ref, x + g.box_w / 2, y + g.box_h / 2, g.label_h, row.label))
        if row.side is not None:
            items.append(_text(row.ref, x + g.box_w + g.length_gap, y + g.box_h / 2, g.label_h, row.side, anchor="ml"))
        if row.parent is not None:
            px, py = pos[row.parent]
            tx = px + g.trunk_offset
            mid = y + g.box_h / 2
            items += [
                Line(ref=row.ref, role="wire", x1=tx, y1=py, x2=tx, y2=mid),
                Line(ref=row.ref, role="wire", x1=tx, y1=mid, x2=x, y2=mid),
            ]
    items.append(_text(rows[0].ref, x0, top + g.title_gap, th, caption, anchor="bl"))
    fi = g.frame_inset
    items.append(Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi))
    filled = {
        "title": name,
        "scale": TextContent(key="tb.scale.none"),
        "sheet": TextContent(key="tb.sheet_of", args={"page": "1", "pages": "1"}),
    }
    items += title_block(spec, tpl, (width - fi, fi), filled, spec_hash(spec)[:12])
    title = {"drawing": name, "project": TextContent(literal=spec.project.name)}
    return Drawing(spec_hash=spec_hash(spec), sheet=Sheet(width=width, height=height, title=title), items=items)
