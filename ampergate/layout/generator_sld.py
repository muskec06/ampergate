# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Standby supply single-line block diagram (phase 10 step 04, D-078).

Network supply (ref: the root panel, the supply point) and the generator (ref: generator id) on the
top level, both wired into the transfer switch (ref: generator id) below; the transfer switch feeds
a bus with one box per backed load (ref: panel or circuit id). Labels inside the boxes; sizes from
generator_sld.yaml.
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.drawing.model import Anchor, Drawing, Item, Line, Rect, Sheet, Text, TextContent
from ampergate.drawing.textwidth import box_width
from ampergate.layout.template import block_height, fit_sheet, load_template, title_block
from ampergate.rules.builtin import spec_hash
from ampergate.spec.model import Spec


class SldGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    box_w: float
    box_h: float
    source_gap: float
    level_gap: float
    load_gap: float
    margin: float
    frame_inset: float
    text_height: float
    label_h: float
    title_gap: float
    block_gap: float


@cache
def grid() -> SldGrid:
    text = files("ampergate.layout").joinpath("generator_sld.yaml").read_text(encoding="utf-8")
    return SldGrid.model_validate(cast(object, yaml.safe_load(text)))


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


def layout_generator_sld(spec: Spec, calc: CalcResult) -> Drawing | None:
    gr = calc.generator
    if gr is None:
        return None
    g = grid()
    root = next(p.id for p in spec.panels if p.parent is None)
    n = len(gr.loads)
    loads_w = n * g.box_w + (n - 1) * g.load_gap
    sources_w = 2 * g.box_w + g.source_gap
    body_w = max(loads_w, sources_w)
    body_h = 2 * g.level_gap + 3 * g.box_h + 4 * g.label_h
    tpl = load_template(spec.project.template)
    th = g.text_height
    x0 = g.margin + 20
    y0 = g.margin + block_height(spec, tpl) + g.block_gap
    width, height = fit_sheet(
        tpl,
        max(x0 + body_w + 40 + g.margin, tpl.title_block.width + 2 * g.margin),
        y0 + body_h + g.title_gap + 3 * th + g.margin,
    )
    cx = x0 + body_w / 2
    top = y0 + body_h
    items: list[Item] = []
    # level 1: network and generator
    ys = top - g.box_h
    nx = cx - g.source_gap / 2 - g.box_w
    gx = cx + g.source_gap / 2
    src = spec.supply.source
    if src is not None and src.kind == "network" and src.ik_ka is not None:
        net = TextContent(key="gen.sld.network_ik", args={"ik": f"{src.ik_ka:g}"})
    else:
        net = TextContent(key="gen.sld.network")
    gen_label = TextContent(
        key="gen.sld.generator",
        args={"id": gr.id, "set": gr.chosen or "-", "kva": f"{gr.rated_kva or 0:g}"},
    )
    items += [
        Rect(ref=root, role="device", x=nx, y=ys, w=g.box_w, h=g.box_h),
        Rect(ref=gr.id, role="device", x=gx, y=ys, w=g.box_w, h=g.box_h),
        _text(root, nx + g.box_w / 2, ys + g.box_h / 2, g.label_h, net),
        _text(gr.id, gx + g.box_w / 2, ys + g.box_h / 2, g.label_h, gen_label),
    ]
    # level 2: transfer switch
    ya = ys - g.level_gap - g.box_h
    ax = cx - g.box_w / 2
    items += [
        Rect(ref=gr.id, role="device", x=ax, y=ya, w=g.box_w, h=g.box_h),
        _text(gr.id, cx, ya + g.box_h / 2, g.label_h, TextContent(key="gen.sld.ats")),
        Line(ref=root, role="wire", x1=nx + g.box_w / 2, y1=ys, x2=cx - g.box_w / 4, y2=ya + g.box_h),
        Line(ref=gr.id, role="wire", x1=gx + g.box_w / 2, y1=ys, x2=cx + g.box_w / 4, y2=ya + g.box_h),
    ]
    # level 3: bus and backed loads
    yl = ya - g.level_gap - g.box_h
    bus_y = yl + g.box_h + g.level_gap / 3
    lx = cx - loads_w / 2
    items.append(Line(ref=gr.id, role="wire", x1=cx, y1=ya, x2=cx, y2=bus_y))
    if n > 1:
        first, last = lx + g.box_w / 2, lx + loads_w - g.box_w / 2
        items.append(Line(ref=gr.id, role="wire", x1=first, y1=bus_y, x2=last, y2=bus_y))
    for i, load in enumerate(gr.loads):
        x = lx + i * (g.box_w + g.load_gap)
        label = TextContent(key="gen.sld.load", args={"id": load.id, "kva": f"{load.apparent_va / 1000:.1f}"})
        items += [
            Line(ref=load.id, role="wire", x1=x + g.box_w / 2, y1=bus_y, x2=x + g.box_w / 2, y2=yl + g.box_h),
            Rect(ref=load.id, role="device", x=x, y=yl, w=g.box_w, h=g.box_h),
            _text(load.id, x + g.box_w / 2, yl + g.box_h / 2, g.label_h, label),
        ]
    caption = TextContent(
        key="gen.sld.caption",
        args={"kva": f"{gr.required_kva:.1f}", "d": f"{gr.derating:g}"},
    )
    items.append(_text(gr.id, x0, top + g.title_gap, th, caption, anchor="bl"))
    fi = g.frame_inset
    items.append(Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi))
    name = TextContent(key="drawing.title.generator_sld", args={"id": gr.id})
    filled = {
        "title": name,
        "scale": TextContent(key="tb.scale.none"),
        "sheet": TextContent(key="tb.sheet_of", args={"page": "1", "pages": "1"}),
    }
    items += title_block(spec, tpl, (width - fi, fi), filled, spec_hash(spec)[:12])
    title = {"drawing": name, "project": TextContent(literal=spec.project.name)}
    return Drawing(spec_hash=spec_hash(spec), sheet=Sheet(width=width, height=height, title=title), items=items)
