# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Compensation panel single-line diagram (D-045; sheet filled D-103).

From the bank's panel (ref of every item) down: main breaker, step bus, one column per capacitor
step with breaker, contactor and capacitor and its reactive power, and the reactive power relay in
a column of its own on the left. Not to scale.
"""

from __future__ import annotations

from ampergate.calc.load import CalcResult
from ampergate.drawing.model import Drawing, TextContent
from ampergate.layout.parts import Canvas, finish, key_label, literal_label, widest
from ampergate.layout.single_line import bus, centres, grid, id_note, plan, under, under_height
from ampergate.spec.model import Spec

DEVICE = 10.0  # height of breaker, contactor, capacitor and relay (symbols.yaml)
PANEL = 12.0


def layout_compensation(spec: Spec, calc: CalcResult) -> Drawing | None:
    """The compensation panel diagram, or None when the spec has no compensation."""
    comp = calc.compensation
    if comp is None:
        return None
    g = grid()
    h = g.text_height
    pid = comp.panel
    panel = next(p for p in spec.panels if p.id == pid)
    source = [literal_label(panel.name, g.heading_height, "heading")]
    steps = [
        [
            key_label("comp.step", g.heading_height, "heading", n=str(i)),
            key_label("comp.kvar", h, kvar=f"{q / 1000:g}"),
        ]
        for i, q in enumerate(comp.steps_var, start=1)
    ]
    relay = key_label("comp.relay", h)
    none = [key_label("comp.no_steps", h)] if not steps else []
    widths = [max(20.0, widest(labels)) + g.column_gap for labels in ([relay], *(steps or [none]))]
    used = ["panel", "breaker", "relay", *(["contactor", "capacitor"] if steps else [])]
    fixed = PANEL + 4 * DEVICE + max((under_height(labels) for labels in steps), default=0.0)
    total: dict[str, str | int] = {"kvar": f"{comp.bank_var / 1000:g}", "pf": f"{comp.power_factor_after:.2f}"}
    # Links: panel-breaker, breaker-bus, bus-breaker, breaker-contactor, contactor-capacitor.
    pl = plan(spec, max(sum(widths), 80.0), fixed, 5, used, [TextContent(key="comp.total", args=total)])
    canvas = Canvas()

    xs = centres(widths, pl.kx, pl.cx)
    y = pl.top - PANEL
    canvas.symbol(pid, "panel", pl.cx, y)
    canvas.stack(pid, pl.cx + 10 + g.gap, y + PANEL / 2, source, [id_note(pid)], "l")
    canvas.wire(pid, (pl.cx, y), (pl.cx, y - pl.link))
    y -= pl.link + DEVICE
    canvas.symbol(pid, "breaker", pl.cx, y)
    y_bus = y - pl.link
    canvas.wire(pid, (pl.cx, y), (pl.cx, y_bus))
    bus(canvas, pid, [pl.cx, *(xs if steps else xs[:1])], y_bus)
    for x in sorted({pl.cx, *(xs if steps else xs[:1])}):
        canvas.node(pid, x, y_bus)
    y_first = y_bus - pl.link - DEVICE
    canvas.wire(pid, (xs[0], y_bus), (xs[0], y_first + DEVICE))
    canvas.symbol(pid, "relay", xs[0], y_first)
    under(canvas, pid, xs[0], y_first, [relay])
    for x, labels in zip(xs[1:], steps, strict=False):
        at = y_bus
        for name in ("breaker", "contactor", "capacitor"):
            canvas.wire(pid, (x, at), (x, at - pl.link))
            at -= pl.link + DEVICE
            canvas.symbol(pid, name, x, at)
        under(canvas, pid, x, at, labels)
    if none:
        canvas.text(pid, xs[1], y_first + DEVICE / 2, none[0], "mc")
    canvas.items += pl.legend
    name = TextContent(key="drawing.title.compensation")
    return finish(spec, canvas, (pl.width, pl.height), name, g.frame_inset, used)
