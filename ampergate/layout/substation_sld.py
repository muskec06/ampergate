# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""MV/LV substation single-line diagram (phase 12 step 03, D-086; symbols D-103).

Top to bottom: MV busbar (ref: substation id) with one cell symbol per MV cell in spec order (ref:
cell id); from the transformer cell the transformer (ref: transformer id) with ratings and loading;
the LV main incoming device and the LV busbar (ref: root panel); one column per outgoing feeder of
the root panel (ref: child panel or root circuit id) with breaker, cable and panel. A cell symbol
shows the kind of the cell, not its devices: the spec does not name them. Not to scale.
"""

from __future__ import annotations

from ampergate.calc.load import CalcResult
from ampergate.drawing.model import Drawing, TextContent
from ampergate.layout.parts import Canvas, Label, finish, key_label, literal_label, num, widest
from ampergate.layout.single_line import bus, centres, circuit_kind, grid, id_note, plan, under, under_height
from ampergate.spec.model import Spec

CELL = 12.0  # symbol heights (symbols.yaml)
TRANSFORMER = 14.0
BREAKER = 10.0
PANEL = 12.0
LOAD = 6.5


def layout_substation_sld(spec: Spec, calc: CalcResult) -> Drawing | None:
    sub, tr = spec.substation, calc.transformer
    if sub is None or tr is None:
        return None
    g = grid()
    h = g.text_height
    root = tr.root

    group = tr.vector_group or "-"
    tr_labels = [
        key_label("sub.tr.rating", h, id=tr.id, kva=f"{tr.sn_kva:g}", group=group, uk=f"{tr.uk_pct:g}"),
        key_label("sub.tr.voltage", h, kv=f"{tr.primary_kv:g}", v=f"{spec.supply.voltage_v:g}"),
        key_label("sub.tr.loading", h, kva=f"{tr.demand_kva:.1f}", pct=f"{tr.loading_pct:.1f}"),
    ]
    rated = "-" if tr.incoming_rated_a is None else f"{tr.incoming_rated_a:g}"
    main_labels = [
        key_label("sub.lv_main", h, id=root),
        key_label("sub.lv_main.device", h, device=tr.incoming_device or "-", a=rated),
    ]
    side_w = CELL / 2 + g.gap + max(widest(tr_labels), widest(main_labels))

    cells: list[tuple[Label, Label]] = []
    cell_w: list[float] = []
    for c in sub.mv_cells:
        kind = (
            key_label(f"sub.cell.{c.kind}", h, id=c.id)
            if c.rated_a is None
            else key_label(f"sub.cell.{c.kind}.rated", h, id=c.id, a=f"{c.rated_a:g}")
        )
        cells.append((literal_label(c.label, g.heading_height, "heading"), kind))
        reach = CELL / 2 + g.gap + widest(list(cells[-1]))
        # Symbol at the left of its column, texts on its right.
        cell_w.append(CELL / 2 + max(reach, side_w if c.kind == "transformer" else 0.0) + g.column_gap)

    sel = calc.selection.items if calc.selection is not None else {}
    names = {p.id: literal_label(p.name, g.heading_height, "heading") for p in spec.panels if p.parent == root}
    names |= {c.id: circuit_kind(c.kind) for c in spec.circuits if c.panel_id == root}
    feeders: list[tuple[str, list[Label], list[Label]]] = []
    feeder_w: list[float] = []
    for fid, name in names.items():
        s = sel.get(fid)
        beside: list[Label] = []
        cable: list[Label] = []
        if s is not None and s.breaker is not None:
            beside.append(key_label("riser.breaker", h, series=s.breaker.series, rated=num(s.breaker.rated_a, 0)))
        if s is not None and s.cable is not None:
            cable.append(key_label("riser.cable", h, type=s.cable.type, mm2=f"{s.cable.mm2:g}"))
        feeders.append((fid, beside, cable))
        feeder_w.append(max(20.0, name.width, 2 * (g.gap + 1 + widest([*beside, *cable]))) + g.column_gap)

    panels = {p.id for p in spec.panels}
    used = list(dict.fromkeys(f"mv-{c.kind}" for c in sub.mv_cells))
    used += ["transformer", "breaker"]
    used += ["panel"] if any(f in panels for f, _, _ in feeders) else []
    used += ["load"] if any(f not in panels for f, _, _ in feeders) else []
    head = g.note_height + 2
    foot = under_height([literal_label("x", g.heading_height), id_note(root)])
    fixed = head + CELL + TRANSFORMER + 2 * BREAKER + PANEL + foot
    notes = [TextContent(key="sub.caption", args={"id": sub.id})]
    # Links: bus-cell, cell-transformer, transformer-main, main-bus, bus-breaker, breaker-panel (2).
    pl = plan(spec, max(sum(cell_w), sum(feeder_w)), fixed, 7, used, notes)
    canvas = Canvas()

    y_mv = pl.top - head
    xs = [x - (w - CELL - g.column_gap) / 2 for x, w in zip(centres(cell_w, pl.kx, pl.cx), cell_w, strict=True)]
    bus(canvas, sub.id, xs, y_mv, key_label("sub.mv_bus", g.note_height, "note", kv=f"{tr.primary_kv:g}"))
    y_cell = y_mv - pl.link - CELL / 2
    x_tr = pl.cx
    for c, x, (label, kind) in zip(sub.mv_cells, xs, cells, strict=True):
        canvas.node(sub.id, x, y_mv)
        canvas.wire(c.id, (x, y_mv), (x, y_cell + CELL / 2))
        canvas.symbol(c.id, f"mv-{c.kind}", x, y_cell)
        canvas.stack(c.id, x + CELL / 2 + g.gap, y_cell, [label], [kind], "l")
        if c.kind == "transformer":
            x_tr = x
    y = y_cell - CELL / 2
    canvas.wire(tr.id, (x_tr, y), (x_tr, y - pl.link))
    y -= pl.link + TRANSFORMER
    canvas.symbol(tr.id, "transformer", x_tr, y)
    canvas.stack(tr.id, x_tr + CELL / 2 + g.gap, y + TRANSFORMER / 2, tr_labels[:1], tr_labels[1:], "l")
    canvas.wire(root, (x_tr, y), (x_tr, y - pl.link))
    y -= pl.link + BREAKER
    canvas.symbol(root, "breaker", x_tr, y)
    canvas.stack(root, x_tr + CELL / 2 + g.gap, y + BREAKER / 2, main_labels[:1], main_labels[1:], "l")
    y_lv = y - pl.link
    canvas.wire(root, (x_tr, y), (x_tr, y_lv))
    canvas.node(root, x_tr, y_lv)
    xs = centres(feeder_w, pl.kx, pl.cx)
    bus(canvas, root, [x_tr, *xs], y_lv, key_label("sub.lv_bus", g.note_height, "note", v=f"{spec.supply.voltage_v:g}"))
    y_brk = y_lv - pl.link - BREAKER
    y_end = y_brk - 2 * pl.link
    for (fid, beside, cable), x in zip(feeders, xs, strict=True):
        canvas.node(root, x, y_lv)
        canvas.wire(fid, (x, y_lv), (x, y_brk + BREAKER))
        canvas.symbol(fid, "breaker", x, y_brk)
        canvas.wire(fid, (x, y_brk), (x, y_end))
        for lb in beside:
            canvas.text(fid, x + g.gap + 1, y_brk + BREAKER / 2, lb, "ml")
        for lb in cable:
            canvas.text(fid, x + g.gap + 1, (y_brk + y_end) / 2, lb, "ml")
        if fid in panels:
            canvas.symbol(fid, "panel", x, y_end - PANEL)
            under(canvas, fid, x, y_end - PANEL, [names[fid], id_note(fid)])
        else:
            canvas.symbol(fid, "load", x, y_end)
            under(canvas, fid, x, y_end - LOAD, [names[fid], id_note(fid)])
    canvas.items += pl.legend
    name = TextContent(key="drawing.title.substation_sld", args={"name": sub.name})
    return finish(spec, canvas, (pl.width, pl.height), name, g.frame_inset, used)
