# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Earthing scheme (D-103): main earthing terminal above the ground line, one column per electrode
in the ground with its type, dimensions from the spec and calculated resistance. Not to scale.
"""

from __future__ import annotations

from ampergate.calc.load import CalcResult
from ampergate.drawing.model import Drawing, Line, Rect, TextContent
from ampergate.layout.parts import Canvas, Label, finish, key_label, literal_label, widest
from ampergate.layout.single_line import bus, centres, grid, plan, under, under_height
from ampergate.spec.model import Spec

TERMINAL = 4.0  # symbol heights (symbols.yaml)
ELECTRODE = 12.0


def layout_earthing(spec: Spec, calc: CalcResult) -> Drawing | None:
    """The earthing scheme, or None when the spec has no electrodes."""
    er = calc.earthing
    if er is None:
        return None
    g = grid()
    h = g.text_height
    texts: list[list[Label]] = []
    for e in spec.earthing.electrodes:
        r = er.electrodes[e.id].resistance_ohm
        texts.append(
            [
                key_label(f"earth.type.{e.type}", g.heading_height, "heading"),
                key_label("earth.length", h, l=f"{e.length_m:g}")
                if e.depth_m is None
                else key_label("earth.length_depth", h, l=f"{e.length_m:g}", d=f"{e.depth_m:g}"),
                key_label("earth.r_none", h) if r is None else key_label("earth.r", h, r=f"{r:.2f}"),
                literal_label(e.id, g.note_height, "note"),
            ]
        )
    met = key_label("earth.met", g.heading_height, "heading")
    widths = [max(24.0, widest(labels)) + 2 * g.column_gap for labels in texts]
    used = ["terminal", *dict.fromkeys(f"earth-{e.type}" for e in spec.earthing.electrodes)]
    notes: list[TextContent] = []
    if er.lower_bound_ohm is not None and er.best_single_ohm is not None:
        args: dict[str, str | int] = {"low": f"{er.lower_bound_ohm:.2f}", "high": f"{er.best_single_ohm:.2f}"}
        notes.append(TextContent(key="earth.bounds", args=args))
    fixed = met.height + 3 + TERMINAL + ELECTRODE + max(under_height(labels) for labels in texts) + 4
    # Links: terminal-bus, bus-ground line, ground line-electrode.
    pl = plan(spec, max(sum(widths), 100.0), fixed, 3, used, notes)
    canvas = Canvas()

    canvas.text("sheet", pl.cx, pl.top, met, "tc")
    y = pl.top - met.height - 3 - TERMINAL
    canvas.symbol("sheet", "terminal", pl.cx, y)
    y_bus = y - pl.link
    canvas.wire("sheet", (pl.cx, y), (pl.cx, y_bus))
    xs = centres(widths, pl.kx, pl.cx)
    bus(canvas, "sheet", [pl.cx, *xs], y_bus)
    canvas.node("sheet", pl.cx, y_bus)
    y_ground = y_bus - pl.link
    y_el = y_ground - pl.link
    left, right = g.frame_inset, pl.width - g.frame_inset
    canvas.items.append(Rect(ref="sheet", role="zone", x=left, y=pl.low, w=right - left, h=y_ground - pl.low))
    canvas.items.append(Line(ref="sheet", role="table", x1=left, y1=y_ground, x2=right, y2=y_ground))
    canvas.text("sheet", g.margin, y_ground + 1.6, key_label("earth.ground", g.note_height, "note"))
    for e, x, labels in zip(spec.earthing.electrodes, xs, texts, strict=True):
        if x != pl.cx:
            canvas.node("sheet", x, y_bus)
        canvas.wire(e.id, (x, y_bus), (x, y_el))
        canvas.symbol(e.id, f"earth-{e.type}", x, y_el)
        under(canvas, e.id, x, y_el - ELECTRODE, labels)
    canvas.items += pl.legend
    name = TextContent(key="drawing.title.earthing")
    return finish(spec, canvas, (pl.width, pl.height), name, g.frame_inset, used)
