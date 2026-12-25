# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Standby supply single-line diagram (phase 10 step 04, D-078; symbols D-103).

Network supply (ref: the root panel, the supply point) and generator (ref: generator id) meet in
the transfer switch (ref: generator id); below it the bus with one symbol per backed load (ref:
panel or circuit id) with its apparent power. Not to scale.
"""

from __future__ import annotations

from ampergate.calc.load import CalcResult
from ampergate.drawing.model import Drawing, TextContent
from ampergate.layout.parts import Canvas, finish, key_label, literal_label, widest
from ampergate.layout.single_line import bus, centres, circuit_kind, grid, id_note, plan, under, under_height
from ampergate.spec.model import Spec

SOURCE = 12.0  # symbol heights (symbols.yaml)
SWITCH = 14.0
SWITCH_IN = 10.0  # x of the transfer switch inputs
PANEL = 12.0
LOAD = 6.5


def layout_generator_sld(spec: Spec, calc: CalcResult) -> Drawing | None:
    gr = calc.generator
    if gr is None:
        return None
    g = grid()
    h = g.text_height
    root = next(p.id for p in spec.panels if p.parent is None)
    src = spec.supply.source
    s = spec.supply
    net = [key_label("gen.sld.network", g.heading_height, "heading")]
    net_below = [key_label("riser.supply", h, phases=str(s.phases), voltage=f"{s.voltage_v:g}", system=s.system)]
    if src is not None and src.kind == "network" and src.ik_ka is not None:
        net_below.append(key_label("gen.sld.ik", h, ik=f"{src.ik_ka:g}"))
    gen = [key_label("gen.sld.generator", g.heading_height, "heading")]
    gen_below = [key_label("gen.sld.set", h, set=gr.chosen or "-", kva=f"{gr.rated_kva or 0:g}"), id_note(gr.id)]
    ats = key_label("gen.sld.ats", g.heading_height, "heading")
    names = {p.id: literal_label(p.name, g.heading_height, "heading") for p in spec.panels}
    names |= {c.id: circuit_kind(c.kind) for c in spec.circuits}
    loads = [
        (x, [names[x.id], key_label("gen.sld.kva", h, kva=f"{x.apparent_va / 1000:.1f}"), id_note(x.id)])
        for x in gr.loads
    ]
    load_w = [max(20.0, widest(labels)) + g.column_gap for _, labels in loads]
    text_w = max(widest([*net, *net_below]), widest([*gen, *gen_below]))
    # Sources stand left and right of the switch, their texts outside.
    source_x = 30.0
    body_w = max(sum(load_w), 2 * (source_x + SOURCE / 2 + g.gap + text_w))
    used = ["network", "generator", "ats"]
    used += ["panel"] if any(x.kind == "panel" for x, _ in loads) else []
    used += ["load"] if any(x.kind == "circuit" for x, _ in loads) else []
    fixed = SOURCE + SWITCH + PANEL + max(under_height(labels) for _, labels in loads)
    notes = [TextContent(key="gen.sld.caption", args={"kva": f"{gr.required_kva:.1f}", "d": f"{gr.derating:g}"})]
    pl = plan(spec, body_w, fixed, 4, used, notes)
    canvas = Canvas()

    source_x *= pl.kx
    y = pl.top - SOURCE
    y_ats = y - 2 * pl.link - SWITCH
    for ref, name, d, above, below in ((root, "network", -1, net, net_below), (gr.id, "generator", 1, gen, gen_below)):
        x = pl.cx + d * source_x
        canvas.symbol(ref, name, x, y)
        canvas.stack(ref, x + d * (SOURCE / 2 + g.gap), y + SOURCE / 2, above, below, "l" if d > 0 else "r")
        x_in = pl.cx + d * SWITCH_IN
        canvas.wire(ref, (x, y), (x, y - pl.link), (x_in, y - pl.link), (x_in, y_ats + SWITCH))
    canvas.symbol(gr.id, "ats", pl.cx, y_ats)
    canvas.text(gr.id, pl.cx + SWITCH_IN + g.gap, y_ats + SWITCH / 2, ats, "ml")
    y_bus = y_ats - pl.link
    canvas.wire(gr.id, (pl.cx, y_ats), (pl.cx, y_bus))
    xs = centres(load_w, pl.kx, pl.cx)
    if len(loads) > 1:
        canvas.node(gr.id, pl.cx, y_bus)
        bus(canvas, gr.id, [pl.cx, *xs], y_bus)
    y_end = y_bus - pl.link
    for (load, labels), x in zip(loads, xs, strict=True):
        if x != pl.cx:
            canvas.node(gr.id, x, y_bus)
        canvas.wire(load.id, (x, y_bus), (x, y_end))
        if load.kind == "panel":
            canvas.symbol(load.id, "panel", x, y_end - PANEL)
            under(canvas, load.id, x, y_end - PANEL, labels)
        else:
            canvas.symbol(load.id, "load", x, y_end)
            under(canvas, load.id, x, y_end - LOAD, labels)
    canvas.items += pl.legend
    name = TextContent(key="drawing.title.generator_sld", args={"id": gr.id})
    return finish(spec, canvas, (pl.width, pl.height), name, g.frame_inset, used)
