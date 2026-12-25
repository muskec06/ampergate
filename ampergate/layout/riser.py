# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Riser diagram (kolon şeması) layout: spec + calc -> AGD drawing (D-100).

The sheet is a section through the building: storeys (spec `building.levels`) are stacked with the
lowest at the bottom. The root panel stands in its storey with its busbar above it. Every feeder
leaves the busbar in its own vertical lane with breaker and meter, runs to its storey and branches
off to its panel left or right of the lanes. Lanes are ordered so that a feeder leaving early lies
further out: feeders of the root panel never cross. Panels behind a sub-panel stand in a further
column on the same side, their devices on the branch. A panel owns one row of its storey and
column, so items of different panels do not overlap. Without `building` there is one unnamed
storey. After the sheet is chosen, rows and branches are stretched to fill it. Grid: riser.yaml.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.drawing.model import Drawing, Line, SymbolRef, TextContent
from ampergate.layout.legend import legend
from ampergate.layout.parts import Canvas, Label, finish, key_label, literal_label, num, storey_bands, widest
from ampergate.layout.template import block_height, fit_sheet, load_template
from ampergate.spec.model import Panel, Spec


class RiserGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    margin: float
    frame_inset: float
    level_w: float
    row_height: float
    row_max: float
    branch_extra_max: float
    empty_level: float
    lane_pitch: float
    inner_pitch: float
    panel_w: float
    panel_h: float
    gap: float
    main_panel: float
    busbar: float
    gear_h: float
    gear_gap: float
    strip_gap: float
    text_height: float
    heading_height: float
    note_height: float


@cache
def grid() -> RiserGrid:
    text = files("ampergate.layout").joinpath("riser.yaml").read_text(encoding="utf-8")
    return RiserGrid.model_validate(cast(object, yaml.safe_load(text)))


@dataclass
class Node:
    panel: Panel
    level: int
    children: list[Node] = field(default_factory=lambda: list[Node]())
    above: list[Label] = field(default_factory=lambda: list[Label]())
    """Texts above the row axis outside the panel symbol, the nearest first; `below` likewise."""
    below: list[Label] = field(default_factory=lambda: list[Label]())
    way: Label | None = None
    """Breaker text at the busbar (or on the branch behind a sub-panel)."""
    feed_above: list[Label] = field(default_factory=lambda: list[Label]())
    feed_below: list[Label] = field(default_factory=lambda: list[Label]())
    gear: list[str] = field(default_factory=lambda: list[str]())
    side: int = 0
    tier: int = 0
    row: int = 0
    lane: float = 0.0
    x: float = 0.0
    y: float = 0.0


def _labels(node: Node, calc: CalcResult) -> None:
    g = grid()
    h = g.text_height
    p = node.panel
    pr = calc.panels[p.id]
    node.above = [literal_label(p.name, g.heading_height, "heading")]
    node.below = [
        key_label("riser.panel.load", h, power=num(pr.demand_w / 1000), current=num(pr.current_a)),
        literal_label(p.id, g.note_height, "note"),
    ]
    if p.parent is None or p.feeder is None:
        return
    node.gear = ["breaker"]
    sel = calc.selection.items.get(p.id) if calc.selection is not None else None
    if sel is not None and sel.breaker is not None:
        node.way = key_label("riser.breaker", h, series=sel.breaker.series, rated=num(sel.breaker.rated_a, 0))
    if sel is not None and sel.cable is not None:
        node.feed_above.append(key_label("riser.cable", h, type=sel.cable.type, mm2=f"{sel.cable.mm2:g}"))
    vd = calc.voltage_drop.items.get(p.id) if calc.voltage_drop is not None else None
    length = num(p.feeder.length_m, 1)
    if vd is not None:
        node.feed_below.append(
            key_label("riser.length_vd", h, length=length, vd=num(vd.drop_pct), total=num(vd.cumulative_pct))
        )
    else:
        node.feed_below.append(key_label("riser.length", h, length=length))
    meter = p.feeder.meter
    if meter is not None and meter.kind != "none":
        node.gear.append("meter")
        node.feed_below.append(key_label(f"riser.meter.{meter.kind}", g.note_height, "note", id=meter.id or ""))


def arrange(root: Node) -> dict[tuple[int, int, int], int]:
    """Side, tier (column) and row of every panel; returns the rows used per (level, side, tier)."""
    taken: dict[tuple[int, int, int], dict[int, str]] = {}

    def used(level: int, side: int, tier: int) -> dict[int, str]:
        return taken.setdefault((level, side, tier), {})

    totals = {-1: 0, 1: 0}
    for c in root.children:
        c.side = min((-1, 1), key=lambda s: (len(used(c.level, s, 1)), totals[s], s))
        totals[c.side] += 1
        c.tier = 1
        c.row = len(used(c.level, c.side, 1))
        used(c.level, c.side, 1)[c.row] = c.panel.id
    column = root.children
    while column:
        # The row of a sub-panel is held in the next column for its own line outwards.
        for q in column:
            if q.children:
                used(q.level, q.side, q.tier + 1)[q.row] = f"line {q.panel.id}"
        following: list[Node] = []
        for q in column:
            for c in q.children:
                c.side, c.tier = q.side, q.tier + 1
                rows = used(c.level, c.side, c.tier)
                if c.level == q.level and rows.get(q.row) == f"line {q.panel.id}":
                    c.row = q.row
                else:
                    c.row = next(i for i in range(len(rows) + 1) if i not in rows)
                rows[c.row] = c.panel.id
                following.append(c)
        column = following
    return {k: max(v) + 1 for k, v in taken.items() if v}


def layout_riser(spec: Spec, calc: CalcResult) -> Drawing:
    """Lay out the riser diagram of the whole panel tree on one sheet."""
    g = grid()
    levels = spec.building.levels if spec.building is not None else []
    index = {x.id: i for i, x in enumerate(levels)}
    nodes = {p.id: Node(panel=p, level=index[p.level] if p.level is not None else 0) for p in spec.panels}
    root = next(n for n in nodes.values() if n.panel.parent is None)
    for p in spec.panels:
        if p.parent is not None:
            nodes[p.parent].children.append(nodes[p.id])
    for n in nodes.values():
        _labels(n, calc)
    n_levels = max(1, len(levels))
    used = arrange(root)
    rows = [max((v for (lv, _, _), v in used.items() if lv == i), default=0) for i in range(n_levels)]

    # Lanes of the root feeders, nearest target outermost; feeders to lower storeys leave downwards,
    # outside the main panel and its texts.
    main = calc.main_devices
    incoming = next((d for d in main.devices if d.role == "incoming"), None) if main is not None else None
    supply = [
        key_label(
            "riser.supply",
            g.text_height,
            phases=str(spec.supply.phases),
            voltage=num(spec.supply.voltage_v, 0),
            system=spec.supply.system,
        )
    ]
    if incoming is not None and incoming.device is not None and incoming.rated_a is not None:
        supply.append(key_label("riser.breaker", g.text_height, series=incoming.device, rated=num(incoming.rated_a, 0)))
    main_half = g.panel_w / 2 + g.gap * 2 + max(widest(root.above), widest(root.below), widest(supply))
    edge = {-1: 0.0, 1: 0.0}
    for s in (-1, 1):
        kids = [c for c in root.children if c.side == s]
        up = sorted((c for c in kids if c.level >= root.level), key=lambda c: (-c.level, -c.row))
        down = sorted((c for c in kids if c.level < root.level), key=lambda c: (c.level, c.row))
        for i, c in enumerate(up):
            c.lane = s * (i + 0.5) * g.lane_pitch
        first = max(main_half + g.lane_pitch / 2, (len(up) + 0.5) * g.lane_pitch)
        for i, c in enumerate(down):
            c.lane = s * (first + i * g.lane_pitch)
        edge[s] = max([abs(c.lane) for c in kids], default=0.0) + g.lane_pitch / 2 + 2
    way_len = widest([c.way for c in root.children if c.way is not None])
    gear_len = 2 * g.gear_h + g.gear_gap
    block = g.busbar + 3 + max(way_len, gear_len) + g.gap

    # Columns outwards: branch texts, panel symbol, panel texts, inner lanes, next column.
    depth = max((n.tier for n in nodes.values()), default=0)
    feed_w: dict[tuple[int, int], float] = {}
    text_w: dict[tuple[int, int], float] = {}
    inner: dict[tuple[int, int], list[Node]] = {}
    for s in (-1, 1):
        for tier in range(1, depth + 1):
            col = [n for n in nodes.values() if n.side == s and n.tier == tier]
            if not col:
                continue
            gear = (max(len(n.gear) for n in col) * (g.gear_h + g.gear_gap) + 3) if tier > 1 else 0.0
            above = [lb for n in col for lb in ([*n.feed_above, n.way] if tier > 1 and n.way else n.feed_above)]
            feed_w[s, tier] = gear + max(widest(above), widest([lb for n in col for lb in n.feed_below])) + 2 * g.gap
            text_w[s, tier] = max(widest(n.above) for n in col)
            text_w[s, tier] = max(text_w[s, tier], *(widest(n.below) for n in col)) + 2 * g.gap
            inner[s, tier] = [c for q in col for c in q.children]

    def extent(s: int) -> float:
        tiers = [t for t in range(1, depth + 1) if (s, t) in feed_w]
        width = edge[s] + sum(feed_w[s, t] + g.panel_w + text_w[s, t] for t in tiers)
        return max(width + sum(len(inner[s, t]) * g.inner_pitch for t in tiers), main_half)

    tpl = load_template(spec.project.template)
    strip = block_height(spec, tpl)
    weights = sum(rows)
    fixed = block + sum(g.empty_level for i, r in enumerate(rows) if r == 0 and i != root.level)
    need_w = 2 * g.margin + g.level_w + extent(-1) + extent(1)
    used_symbols = ["panel", *(["breaker"] if incoming is not None or len(nodes) > 1 else [])]
    if any("meter" in n.gear for n in nodes.values()):
        used_symbols.append("meter")
    if spec.earthing.electrodes:
        used_symbols.append("earth")
    notes = [TextContent(key="legend.note.riser_load")]
    if calc.voltage_drop is not None:
        notes.append(TextContent(key="legend.note.riser_vd"))
    lx, ly = g.margin + 2, g.frame_inset + strip - 3
    legend_items, legend_w = legend(used_symbols, notes, lx, ly, strip - 5)
    width, height = fit_sheet(
        tpl,
        max(need_w, lx + legend_w + 10 + tpl.title_block.width + g.frame_inset),
        fixed + weights * g.row_height + strip + g.strip_gap + 2 * g.margin,
    )

    # Fill the sheet: stretch rows, then branches; what is left goes evenly around.
    free_h = height - fixed - strip - g.strip_gap - 2 * g.margin
    row_h = min(g.row_max, free_h / weights) if weights else g.row_height
    spare = free_h - weights * row_h
    sides = [s for s in (-1, 1) if (s, 1) in feed_w]
    for s in sides:
        feed_w[s, 1] += min(g.branch_extra_max, max(0.0, width - need_w) / len(sides))
    slack = max(0.0, width - (2 * g.margin + g.level_w + extent(-1) + extent(1)))
    cx = g.margin + g.level_w + extent(-1) + slack / 2
    base: list[float] = []
    y = g.margin + strip + g.strip_gap + (0.0 if levels else spare / 2)
    extra = spare / n_levels if levels else 0.0
    for i, r in enumerate(rows):
        base.append(y)
        y += extra + r * row_h + (block if i == root.level else (g.empty_level if r == 0 else 0.0))
    base.append(y)

    # Positions.
    root.x, root.y = cx, base[root.level] + g.main_panel + g.panel_h / 2
    bus_y = base[root.level] + g.busbar
    for n in nodes.values():
        if n.tier == 0:
            continue
        shift = (block if n.level == root.level else 0.0) + extra / 2
        n.y = base[n.level] + shift + (n.row + 0.5) * row_h
    for s in sides:
        at = edge[s]
        for tier in range(1, depth + 1):
            if (s, tier) not in feed_w:
                break
            for n in nodes.values():
                if n.side == s and n.tier == tier:
                    n.x = cx + s * (at + feed_w[s, tier] + g.panel_w / 2)
            at += feed_w[s, tier] + g.panel_w + text_w[s, tier]
            k = 0
            for q in (n for n in nodes.values() if n.side == s and n.tier == tier):
                # Behind a sub-panel the farthest target takes the innermost lane.
                for c in sorted(q.children, key=lambda c: (-abs(c.y - q.y), c.panel.id)):
                    c.lane = s * (at + (k + 0.5) * g.inner_pitch)
                    k += 1
            at += k * g.inner_pitch
    for c in nodes.values():
        c.lane += cx

    canvas = Canvas()
    items = canvas.items
    text, stack, wire, node = canvas.text, canvas.stack, canvas.wire, canvas.node

    fi = g.frame_inset
    storey_bands(canvas, levels, base, (fi, width - fi), g.margin, g.level_w, g.heading_height, g.note_height)

    # Main panel: supply from below, busbar above, earth to the left.
    rid = root.panel.id
    foot = base[root.level] + 2
    bottom, top = root.y - g.panel_h / 2, root.y + g.panel_h / 2
    if incoming is not None:
        gear_y = bottom - 3 - g.gear_h
        items.append(SymbolRef(ref=rid, role="device", name="breaker", x=cx, y=gear_y, rotation=0))
        wire(rid, (cx, foot), (cx, gear_y))
        wire(rid, (cx, gear_y + g.gear_h), (cx, bottom))
    else:
        wire(rid, (cx, foot), (cx, bottom))
    for i, lb in enumerate(supply):
        text(rid, cx + 2 * g.gap, foot + i * (lb.height + 2.5), lb)
    items.append(SymbolRef(ref=rid, role="device", name="panel", x=cx, y=bottom))
    stack(rid, cx + g.panel_w / 2 + g.gap, root.y, root.above, root.below, "l")
    if spec.earthing.electrodes:
        ex = cx - g.panel_w / 2 - 12
        wire(rid, (cx - g.panel_w / 2, root.y), (ex, root.y))
        items.append(SymbolRef(ref=rid, role="device", name="earth", x=ex, y=root.y))
    if root.children:
        wire(rid, (cx, top), (cx, bus_y))
        node(rid, cx, bus_y)
        ends = [cx, *(c.lane for c in root.children)]
        lo, hi = min(ends) - 4, max(ends) + 4
        items.append(Line(ref=rid, role="bus", x1=lo, y1=bus_y, x2=hi, y2=bus_y))
        if main is not None and main.busbar is not None and main.busbar_rated_a is not None:
            bar = key_label("riser.busbar", g.note_height, "note", name=main.busbar, rated=num(main.busbar_rated_a, 0))
            text(rid, hi + g.gap, bus_y, bar, "ml")

    for n in nodes.values():
        s, pid = n.side, n.panel.id
        if n.tier == 0:
            continue
        inside = n.x - s * g.panel_w / 2
        align = "l" if s > 0 else "r"
        items.append(SymbolRef(ref=pid, role="device", name="panel", x=n.x, y=n.y - g.panel_h / 2))
        stack(pid, n.x + s * (g.panel_w / 2 + g.gap), n.y, n.above, n.below, align)
        if n.tier == 1:
            d = 1 if n.level >= root.level else -1
            at = bus_y
            node(pid, n.lane, bus_y)
            start = bus_y + d * 3
            for name in n.gear:
                wire(pid, (n.lane, at), (n.lane, start))
                at = start + d * g.gear_h
                flip = d > 0 and name == "breaker"  # fixed contact towards the busbar
                items.append(
                    SymbolRef(
                        ref=pid,
                        role="device",
                        name=name,
                        x=n.lane,
                        y=at if d < 0 or flip else start,
                        rotation=180 if flip else 0,
                    )
                )
                start = at + d * g.gear_gap
            wire(pid, (n.lane, at), (n.lane, n.y), (inside, n.y))
            if n.way is not None:
                low = bus_y + 3 if d > 0 else bus_y - 3 - n.way.width
                text(pid, n.lane + 5.2, low, n.way, "bl", 90)
            stack(pid, inside - s * g.gap, n.y, n.feed_above, n.feed_below, "r" if s > 0 else "l")
        else:
            q = nodes[n.panel.parent or ""]
            if n.y != q.y:
                node(pid, n.lane, q.y)
            at = n.lane
            start = n.lane + s * 3
            first = True
            for name in n.gear:
                wire(pid, *([(n.lane, q.y), (n.lane, n.y)] if first else [(at, n.y)]), (start, n.y))
                first = False
                at = start + s * g.gear_h
                items.append(SymbolRef(ref=pid, role="device", name=name, x=at, y=n.y, rotation=90 if s > 0 else 270))
                start = at + s * g.gear_gap
            wire(pid, (at, n.y), (inside, n.y))
            above = [*n.feed_above, *([n.way] if n.way is not None else [])]
            stack(pid, inside - s * g.gap, n.y, above, n.feed_below, "r" if s > 0 else "l")
        if n.children:
            last = max((c.lane for c in n.children), key=lambda v: s * v)
            wire(pid, (n.x + s * g.panel_w / 2, n.y), (last, n.y))

    canvas.items += legend_items
    return finish(spec, canvas, (width, height), TextContent(key="drawing.title.riser"), fi, used_symbols)
