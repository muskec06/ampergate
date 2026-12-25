# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Main panel pre-design front view (phase 8 step 04, D-068).

Cubicle outline, horizontal busbar at the top, the incoming device centred below it and the
outgoing moulded-case devices in one row below that, each drawn with its catalogue width and
height at 1:scale (main_panel.yaml). Devices without a catalogue entry are drawn as a dashed
placeholder box of the smallest device size and labelled; AG-MCCB-001 reports them. On the right the
device list by the same numbers (D-104).
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.calc.maindevices import MainDevice
from ampergate.drawing.model import Column, Drawing, Line, Rect, Table, TextContent
from ampergate.layout.parts import Canvas, finish, key_label, literal_label
from ampergate.layout.template import block_height, fit_sheet, load_template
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
    strip_gap: float
    gap: float
    dimension: float
    columns: dict[str, float]
    row_height: float
    text_height: float
    heading_height: float
    note_height: float


@cache
def grid() -> MainGrid:
    text = files("ampergate.layout").joinpath("main_panel.yaml").read_text(encoding="utf-8")
    return MainGrid.model_validate(cast(object, yaml.safe_load(text)))


def _size(d: MainDevice) -> tuple[float, float]:
    if d.width_mm is None or d.height_mm is None:
        return PLACEHOLDER_MM
    return d.width_mm, d.height_mm


def _line(d: MainDevice, mark: int, names: dict[str, str]) -> dict[str, TextContent]:
    size = f"{d.width_mm:g} x {d.height_mm:g}" if d.width_mm is not None and d.height_mm is not None else "-"
    return {
        "mark": TextContent(literal=str(mark)),
        "id": TextContent(literal=d.element_id),
        "role": TextContent(key="main.front.incoming")
        if d.role == "incoming"
        else TextContent(literal=names[d.element_id]),
        "breaker": TextContent(key="main.front.missing") if d.device is None else TextContent(literal=d.device),
        "rated": TextContent(literal="-" if d.rated_a is None else f"{d.rated_a:g}"),
        "load": TextContent(literal=f"{d.load_a:.1f}"),
        "size": TextContent(literal=size),
    }


def layout_main_panel(spec: Spec, calc: CalcResult) -> Drawing | None:
    md = calc.main_devices
    if md is None or not md.devices:
        return None
    g = grid()
    h = g.text_height
    s = 1.0 / g.scale
    names = {p.id: p.name for p in spec.panels} | {c.id: c.id for c in spec.circuits}
    incoming, outgoing = md.devices[0], md.devices[1:]
    in_w, in_h = _size(incoming)
    out_sizes = [_size(d) for d in outgoing]
    row_w = sum(w for w, _ in out_sizes) + g.clearance_mm * max(len(out_sizes) - 1, 0)
    row_h = max((x for _, x in out_sizes), default=0.0)
    bar_h = 10.0 if md.busbar_mm2 is None else max(md.busbar_mm2 / 5.0, 5.0)  # bar drawn edge-on: width shown
    cw = max(g.min_width_mm, in_w + 2 * g.side_mm, row_w + 2 * g.side_mm)
    ch = g.top_mm + bar_h + g.busbar_gap_mm + in_h + (g.row_gap_mm + row_h if outgoing else 0.0) + g.bottom_mm

    table_w = sum(g.columns.values())
    head = g.heading_height + 3
    lines = [_line(d, n, names) for n, d in enumerate(md.devices, start=1)]
    table_h = head + (len(lines) + 1) * g.row_height
    data = [
        key_label("main.front.busbar", h, busbar=md.busbar or "-", rating=f"{md.busbar_rated_a or 0:g}"),
        key_label("main.front.loss", h, loss=f"{md.loss_w:.1f}"),
        key_label("main.front.assumed", g.note_height, "note"),
    ]
    data_h = g.gap + sum(lb.height + 2.5 for lb in data)
    tpl = load_template(spec.project.template)
    strip = block_height(spec, tpl)
    front_w, front_h = cw * s + g.dimension, ch * s + g.dimension
    width, height = fit_sheet(
        tpl,
        2 * g.margin + front_w + g.gap + table_w,
        g.margin + max(front_h, table_h + data_h) + g.strip_gap + strip + g.frame_inset,
    )
    room_w = width - 2 * g.margin - g.gap - table_w
    x0 = g.margin + (room_w - front_w) / 2 + g.dimension
    top = height - g.margin
    y0 = top - ch * s
    canvas = Canvas()
    items = canvas.items
    items.append(Rect(ref=md.panel, role="zone", x=x0, y=y0, w=cw * s, h=ch * s))
    items.append(Rect(ref=md.panel, role="frame", x=x0, y=y0, w=cw * s, h=ch * s))

    # Cubicle dimensions in mm, below and on the left.
    dy, dx = y0 - g.dimension / 2, x0 - g.dimension / 2
    for x1, y1, x2, y2 in (
        (x0, dy, x0 + cw * s, dy),
        (dx, y0, dx, top),
        *((x, dy - 1.5, x, y0 - 1) for x in (x0, x0 + cw * s)),
        *((dx - 1.5, y, x0 - 1, y) for y in (y0, top)),
    ):
        items.append(Line(ref=md.panel, role="table", x1=x1, y1=y1, x2=x2, y2=y2))
    canvas.text(md.panel, x0 + cw * s / 2, dy + 0.8, literal_label(f"{cw:g}", h), "bc")
    canvas.text(md.panel, dx - 0.8 - h, y0 + ch * s / 2 - 5, literal_label(f"{ch:g}", h), "bl", 90)

    bar_y = top - (g.top_mm + bar_h) * s
    bar_x = x0 + g.side_mm / 2 * s
    items.append(Rect(ref=md.panel, role="device", x=bar_x, y=bar_y, w=(cw - g.side_mm) * s, h=bar_h * s))
    iy = bar_y - g.busbar_gap_mm * s - in_h * s
    ix = x0 + (cw - in_w) / 2 * s
    canvas.wire(md.panel, (ix + in_w / 2 * s, iy + in_h * s), (ix + in_w / 2 * s, bar_y))
    placed: list[tuple[MainDevice, float, float, float, float]] = [(incoming, ix, iy, in_w * s, in_h * s)]
    ox = x0 + (cw - row_w) / 2 * s
    oy = iy - g.row_gap_mm * s - row_h * s
    for d, (w, dh) in zip(outgoing, out_sizes, strict=True):
        placed.append((d, ox, oy + (row_h - dh) * s, w * s, dh * s))
        x = ox + w / 2 * s
        if ix - 1 < x < ix + in_w * s + 1:  # the link passes behind the incoming device
            canvas.wire(d.element_id, (x, oy + row_h * s), (x, iy))
            canvas.wire(d.element_id, (x, iy + in_h * s), (x, bar_y))
        else:
            canvas.wire(d.element_id, (x, oy + row_h * s), (x, bar_y))
        ox += (w + g.clearance_mm) * s
    for n, (d, x, y, w, dh) in enumerate(placed, start=1):
        # Outline, terminal covers and toggle; the number leads to the device list.
        items.append(Rect(ref=d.element_id, role="device" if d.device else "table", x=x, y=y, w=w, h=dh))
        canvas.text(d.element_id, x + w + 1.2, y + dh, literal_label(str(n), h, "heading"), "tl")
        if d.device is None:
            continue
        for cover in (y + dh * 0.15, y + dh * 0.85):
            items.append(Line(ref=d.element_id, role="table", x1=x, y1=cover, x2=x + w, y2=cover))
        items.append(Rect(ref=d.element_id, role="table", x=x + w * 0.35, y=y + dh * 0.5, w=w * 0.3, h=dh * 0.2))
        rating = literal_label(f"{d.rated_a or 0:g} A", g.note_height)
        canvas.text(d.element_id, x + w / 2, y + dh * 0.33, rating, "mc")

    tx = width - g.margin - table_w
    canvas.text(md.panel, tx, top, key_label("front.list", g.heading_height, "heading"), "tl")
    columns = [Column(width=w, header=TextContent(key=f"front.col.{c}")) for c, w in g.columns.items()]
    items.append(
        Table(
            ref=md.panel,
            role="table",
            x=tx,
            y=top - head,
            row_height=g.row_height,
            text_height=h,
            columns=columns,
            rows=[[line[c] for c in g.columns] for line in lines],
        )
    )
    y = top - table_h - g.gap
    for lb in data:
        canvas.text(md.panel, tx, y, lb, "tl")
        y -= lb.height + 2.5
    name = TextContent(key="drawing.title.main_panel", args={"panel": names[md.panel]})
    scale = TextContent(key="tb.scale.ratio", args={"scale": f"{g.scale:g}"})
    return finish(spec, canvas, (width, height), name, g.frame_inset, [], scale)
