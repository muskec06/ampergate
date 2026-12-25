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
from ampergate.drawing.model import Circle, Drawing, Line, Rect, TextContent
from ampergate.layout.parts import Canvas, finish, key_label, literal_label
from ampergate.layout.template import block_height, fit_sheet, load_template
from ampergate.spec.model import Spec


class LpsGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    margin: float
    frame_inset: float
    strip_gap: float
    scales: list[int]
    plan_max_w: float
    plan_max_h: float
    label_space: float
    dimension: float
    down_r: float
    label_gap: float
    sample_w: float
    legend_line: float
    heading_height: float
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
    # Legend: samples left, texts right; it stands beside the title block.
    notes = [
        key_label("lps.legend.roof", th, mesh=f"{lr.mesh_m:g}"),
        key_label("lps.legend.down", th, down=str(lr.designed_down)),
        key_label("lps.legend.electrodes", th, electrodes=", ".join(lp.electrodes) or "-"),
        key_label("lps.legend.height", th, h=f"{lp.height_m:g}"),
        key_label("lps.legend.schematic", th, "note"),
    ]
    head = key_label("legend.title", g.heading_height, "heading")
    legend_w = g.sample_w + max(lb.width for lb in notes)
    legend_h = g.heading_height + 3 + len(notes) * g.legend_line
    foot = max(block_height(spec, tpl), legend_h) + g.frame_inset + g.strip_gap
    side, below = g.label_space + g.dimension, g.label_space + g.dimension
    width, height = fit_sheet(
        tpl,
        max(pw + 2 * side + 2 * g.margin, tpl.title_block.width + g.frame_inset + legend_w + 2 * g.margin),
        g.margin + g.label_space + ph + below + foot,
    )
    x0 = round((width - pw) / 2, 3)
    y0 = round(foot + below + (height - g.margin - g.label_space - ph - below - foot) / 2, 3)
    canvas = Canvas()
    items = canvas.items
    items.append(Rect(ref="lightning", role="zone", x=x0, y=y0, w=pw, h=ph))
    items.append(Rect(ref="lightning", role="frame", x=x0, y=y0, w=pw, h=ph))
    for i in range(lr.lines_along_length):
        y = y0 + ph * i / (lr.lines_along_length - 1)
        items.append(Line(ref="lightning", role="wire", x1=x0, y1=y, x2=x0 + pw, y2=y))
    for i in range(lr.lines_along_width):
        x = x0 + pw * i / (lr.lines_along_width - 1)
        items.append(Line(ref="lightning", role="wire", x1=x, y1=y0, x2=x, y2=y0 + ph))
    perimeter = 2 * (pw + ph)
    gap = g.label_gap
    anchors = {"b": (0.0, -gap, "tc"), "r": (gap, 0.0, "ml"), "t": (0.0, gap, "bc"), "l": (-gap, 0.0, "mr")}
    for k in range(lr.designed_down):
        px, py, at = perimeter_point(perimeter * k / lr.designed_down, pw, ph)
        cx, cy = round(x0 + px, 3), round(y0 + py, 3)
        items.append(Circle(ref="lightning", role="device", cx=cx, cy=cy, r=g.down_r))
        items.append(Circle(ref="lightning", role="node", cx=cx, cy=cy, r=g.down_r / 2))
        dx, dy, anchor = anchors[at]
        canvas.text("lightning", cx + dx, cy + dy, key_label("lps.down", th, "heading", n=str(k + 1)), anchor)

    # Building dimensions, below and on the left.
    dy, dx = y0 - below + 2, x0 - side + 2
    for x1, y1, x2, y2 in (
        (x0, dy, x0 + pw, dy),
        (dx, y0, dx, y0 + ph),
        *((x, dy - 1.5, x, dy + 1.5) for x in (x0, x0 + pw)),
        *((dx - 1.5, y, dx + 1.5, y) for y in (y0, y0 + ph)),
    ):
        items.append(Line(ref="lightning", role="table", x1=x1, y1=y1, x2=x2, y2=y2))
    canvas.text("lightning", x0 + pw / 2, dy + 0.8, literal_label(f"{lp.length_m:g} m", th), "bc")
    across = literal_label(f"{lp.width_m:g} m", th)
    canvas.text("lightning", dx - 0.8 - th, y0 + (ph - across.width) / 2, across, "bl", 90)

    lx, ly = g.margin, g.frame_inset + g.strip_gap / 2 + legend_h
    canvas.text("sheet", lx, ly, head, "tl")
    ly -= g.heading_height + 3
    for n, lb in enumerate(notes):
        mid = ly - th / 2
        if n == 0:
            canvas.wire("sheet", (lx, mid), (lx + g.sample_w - 4, mid))
        if n == 1:
            cx = lx + (g.sample_w - 4) / 2
            items.append(Circle(ref="sheet", role="device", cx=cx, cy=mid, r=g.down_r))
            items.append(Circle(ref="sheet", role="node", cx=cx, cy=mid, r=g.down_r / 2))
        canvas.text("sheet", lx + (g.sample_w if n < 2 else 0.0), ly, lb, "tl")
        ly -= g.legend_line
    name = TextContent(key="drawing.title.lightning")
    return finish(spec, canvas, (width, height), name, g.frame_inset, [], TextContent(literal=f"1:{den}"))
