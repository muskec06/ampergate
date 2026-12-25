# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Main panel pre-design front view (phase 8 step 04, D-068).

Cubicle outline, horizontal busbar at the top, the incoming device centred below it and the
outgoing moulded-case devices in one row below that, each drawn with its catalogue width and
height at 1:scale (main_panel.yaml). Devices without a catalogue entry are drawn as a dashed
placeholder box of the smallest device size and labelled; AG-MCCB-001 reports them.
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.calc.maindevices import MainDevice
from ampergate.drawing.model import Anchor, Drawing, Item, Line, Rect, Sheet, Text, TextContent
from ampergate.drawing.textwidth import box_width
from ampergate.layout.template import block_height, fit_sheet, load_template, title_block
from ampergate.rules.builtin import spec_hash
from ampergate.spec.model import Spec

PLACEHOLDER_MM = (100.0, 150.0)


class MainGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    scale: float
    side_mm: float
    top_mm: float
    busbar_gap_mm: float
    row_gap_mm: float
    clearance_mm: float
    bottom_mm: float
    min_width_mm: float
    margin: float
    frame_inset: float
    text_height: float
    label_h: float
    title_gap: float
    block_gap: float


@cache
def grid() -> MainGrid:
    text = files("ampergate.layout").joinpath("main_panel.yaml").read_text(encoding="utf-8")
    return MainGrid.model_validate(cast(object, yaml.safe_load(text)))


def _size(d: MainDevice) -> tuple[float, float]:
    if d.width_mm is None or d.height_mm is None:
        return PLACEHOLDER_MM
    return d.width_mm, d.height_mm


def _label(d: MainDevice) -> TextContent:
    if d.device is None:
        return TextContent(key="main.front.missing", args={"id": d.element_id, "current": f"{d.required_a:.0f}"})
    return TextContent(key="main.front.device", args={"id": d.element_id, "rating": f"{d.rated_a or 0:g}"})


def _text(ref: str, x: float, y: float, h: float, content: TextContent, anchor: Anchor = "bl") -> Text:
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


def layout_main_panel(spec: Spec, calc: CalcResult) -> Drawing | None:
    md = calc.main_devices
    if md is None or not md.devices:
        return None
    g = grid()
    s = 1.0 / g.scale
    incoming, outgoing = md.devices[0], md.devices[1:]
    in_w, in_h = _size(incoming)
    out_sizes = [_size(d) for d in outgoing]
    row_w = sum(w for w, _ in out_sizes) + g.clearance_mm * max(len(out_sizes) - 1, 0)
    row_h = max((h for _, h in out_sizes), default=0.0)
    bar_h = 10.0 if md.busbar_mm2 is None else max(md.busbar_mm2 / 5.0, 5.0)  # bar drawn edge-on: width shown
    cw = max(g.min_width_mm, in_w + 2 * g.side_mm, row_w + 2 * g.side_mm)
    ch = g.top_mm + bar_h + g.busbar_gap_mm + in_h + (g.row_gap_mm + row_h if outgoing else 0.0) + g.bottom_mm
    tpl = load_template(spec.project.template)
    x0 = g.margin + 20
    y0 = g.margin + block_height(spec, tpl) + g.block_gap
    th = g.text_height
    width, height = fit_sheet(
        tpl,
        max(x0 + cw * s + 60 + g.margin, tpl.title_block.width + 2 * g.margin),
        y0 + ch * s + g.title_gap + 3 * th + g.margin,
    )
    items: list[Item] = [Rect(ref=md.panel, role="frame", x=x0, y=y0, w=cw * s, h=ch * s)]
    top = y0 + ch * s
    bar_y = top - (g.top_mm + bar_h) * s
    items.append(
        Rect(ref=md.panel, role="device", x=x0 + g.side_mm / 2 * s, y=bar_y, w=(cw - g.side_mm) * s, h=bar_h * s)
    )
    bar = TextContent(
        key="main.front.busbar",
        args={"busbar": md.busbar or "-", "rating": f"{md.busbar_rated_a or 0:g}"},
    )
    items.append(_text(md.panel, x0 + cw * s + 3, bar_y, g.label_h, bar))
    iy = bar_y - g.busbar_gap_mm * s - in_h * s
    ix = x0 + (cw - in_w) / 2 * s
    items.append(
        Line(ref=md.panel, role="wire", x1=ix + in_w / 2 * s, y1=iy + in_h * s, x2=ix + in_w / 2 * s, y2=bar_y)
    )
    placed: list[tuple[MainDevice, float, float, float, float]] = [(incoming, ix, iy, in_w * s, in_h * s)]
    ox = x0 + (cw - row_w) / 2 * s
    oy = iy - g.row_gap_mm * s - row_h * s
    for d, (w, h) in zip(outgoing, out_sizes, strict=True):
        placed.append((d, ox, oy + (row_h - h) * s, w * s, h * s))
        cx = ox + w / 2 * s
        items.append(Line(ref=d.element_id, role="wire", x1=cx, y1=oy + row_h * s, x2=cx, y2=bar_y))
        ox += (w + g.clearance_mm) * s
    for d, x, y, w, h in placed:
        items.append(Rect(ref=d.element_id, role="device" if d.device else "table", x=x, y=y, w=w, h=h))
        items.append(_text(d.element_id, x + w / 2, y - 1.5, g.label_h, _label(d), anchor="tc"))
    caption = TextContent(
        key="main.front.caption",
        args={"scale": f"{g.scale:g}", "w": f"{cw:g}", "h": f"{ch:g}", "loss": f"{md.loss_w:.1f}"},
    )
    items.append(_text(md.panel, x0, top + g.title_gap, th, caption))
    fi = g.frame_inset
    items.append(Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi))
    panel = next(p for p in spec.panels if p.id == md.panel)
    name = TextContent(key="drawing.title.main_panel", args={"panel": panel.name})
    filled = {
        "title": name,
        "scale": TextContent(key="tb.scale.ratio", args={"scale": f"{g.scale:g}"}),
        "sheet": TextContent(key="tb.sheet_of", args={"page": "1", "pages": "1"}),
    }
    items += title_block(spec, tpl, (width - fi, fi), filled, spec_hash(spec)[:12])
    title = {"drawing": name, "project": TextContent(literal=spec.project.name)}
    return Drawing(spec_hash=spec_hash(spec), sheet=Sheet(width=width, height=height, title=title), items=items)
