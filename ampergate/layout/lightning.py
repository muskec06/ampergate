# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Lightning protection scheme: roof plan of the box-shaped building from the spec dimensions,
roof mesh lines, down conductors spread evenly along the perimeter with their marks, legend
with mesh width, count and earth electrode ids. Not an architectural plan (scope guard).
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.drawing.model import Anchor, Circle, Drawing, Item, Line, Rect, Sheet, Text, TextContent
from ampergate.drawing.textwidth import box_width
from ampergate.layout.template import block_height, fit_sheet, load_template, title_block
from ampergate.rules.builtin import spec_hash
from ampergate.spec.model import Spec


class LpsGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    margin: float
    frame_inset: float
    scales: list[int]
    plan_max_w: float
    plan_max_h: float
    plan_left: float
    plan_gap: float
    legend_offsets: list[float]
    down_r: float
    label_gap: float
    top_space: float
    text_height: float


@cache
def grid() -> LpsGrid:
    text = files("ampergate.layout").joinpath("lightning.yaml").read_text(encoding="utf-8")
    return LpsGrid.model_validate(cast(object, yaml.safe_load(text)))


def perimeter_point(s: float, w: float, h: float) -> tuple[float, float, str]:
    """Point at distance s along the rectangle (0,0)-(w,h), counter-clockwise from the
    lower-left corner, and the side it lies on (b, r, t, l)."""
    if s < w:
        return s, 0.0, "b"
    s -= w
    if s < h:
        return w, s, "r"
    s -= h
    if s < w:
        return w - s, h, "t"
    return 0.0, h - (s - w), "l"


def layout_lightning(spec: Spec, calc: CalcResult) -> Drawing | None:
    lr, lp = calc.lightning, spec.lightning
    if lr is None or lp is None:
        return None
    g = grid()
    th = g.text_height
    tpl = load_template(spec.project.template)
    den = next(
        (d for d in g.scales if lp.length_m * 1000 / d <= g.plan_max_w and lp.width_m * 1000 / d <= g.plan_max_h),
        g.scales[-1],
    )
    pw, ph = lp.length_m * 1000 / den, lp.width_m * 1000 / den
    x0 = g.margin + g.plan_left
    y0 = g.margin + block_height(spec, tpl) + g.plan_gap
    width, height = fit_sheet(
        tpl,
        max(x0 + pw + g.plan_left + g.margin, tpl.title_block.width + 2 * g.margin),
        y0 + ph + g.top_space + g.margin,
    )
    items: list[Item] = []

    def text(x: float, y: float, content: TextContent, anchor: Anchor = "bl") -> None:
        assert content.key is not None
        bw = box_width(content.key, th, **content.args)
        items.append(Text(ref="lightning", role="label", x=x, y=y, anchor=anchor, height=th, box_w=bw, content=content))

    items.append(Rect(ref="lightning", role="frame", x=x0, y=y0, w=pw, h=ph))
    for i in range(lr.lines_along_length):
        y = y0 + ph * i / (lr.lines_along_length - 1)
        items.append(Line(ref="lightning", role="wire", x1=x0, y1=y, x2=x0 + pw, y2=y))
    for i in range(lr.lines_along_width):
        x = x0 + pw * i / (lr.lines_along_width - 1)
        items.append(Line(ref="lightning", role="wire", x1=x, y1=y0, x2=x, y2=y0 + ph))
    perimeter = 2 * (pw + ph)
    gap = g.label_gap
    anchors: dict[str, tuple[float, float, Anchor]] = {
        "b": (0, -gap, "tc"),
        "r": (gap, 0, "ml"),
        "t": (0, gap, "bc"),
        "l": (-gap, 0, "mr"),
    }
    for k in range(lr.designed_down):
        px, py, side = perimeter_point(perimeter * k / lr.designed_down, pw, ph)
        cx, cy = round(x0 + px, 3), round(y0 + py, 3)
        items.append(Circle(ref="lightning", role="device", cx=cx, cy=cy, r=g.down_r))
        dx, dy, anchor = anchors[side]
        text(cx + dx, cy + dy, TextContent(key="lps.down", args={"n": str(k + 1)}), anchor)
    electrodes = ", ".join(lp.electrodes) or "-"
    legend = TextContent(
        key="lps.legend", args={"mesh": f"{lr.mesh_m:g}", "down": str(lr.designed_down), "electrodes": electrodes}
    )
    dims = TextContent(key="lps.dims", args={"l": f"{lp.length_m:g}", "w": f"{lp.width_m:g}", "h": f"{lp.height_m:g}"})
    text(x0, y0 - g.legend_offsets[0], dims, "tl")
    text(x0, y0 - g.legend_offsets[1], legend, "tl")
    fi = g.frame_inset
    items.append(Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi))
    filled = {
        "title": TextContent(key="drawing.title.lightning"),
        "scale": TextContent(literal=f"1:{den}"),
        "sheet": TextContent(key="tb.sheet_of", args={"page": "1", "pages": "1"}),
    }
    items += title_block(spec, tpl, (width - fi, fi), filled, spec_hash(spec)[:12])
    title = {
        "drawing": TextContent(key="drawing.title.lightning"),
        "project": TextContent(literal=spec.project.name),
    }
    return Drawing(spec_hash=spec_hash(spec), sheet=Sheet(width=width, height=height, title=title), items=items)
