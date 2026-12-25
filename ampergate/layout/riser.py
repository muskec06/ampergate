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
from ampergate.drawing.io import symbols
from ampergate.drawing.model import (
    Circle,
    Drawing,
    Item,
    Line,
    Polyline,
    Rect,
    Role,
    Sheet,
    SymbolRef,
    Text,
    TextContent,
)
from ampergate.drawing.textwidth import box_width, text_width
from ampergate.layout.legend import legend
from ampergate.layout.template import block_height, fit_sheet, load_template, title_block
from ampergate.rules.builtin import spec_hash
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


def num(value: float, decimals: int = 2) -> str:
    """Fixed decimals for labels (layout formats numbers; AGD args are strings)."""
    return f"{value:.{decimals}f}"


@dataclass(frozen=True)
class _Label:
    content: TextContent
    width: float
    height: float
    role: Role = "label"


def _key(key: str, height: float, role: Role = "label", **args: str) -> _Label:
    return _Label(TextContent(key=key, args=dict(args)), box_width(key, height, **args), height, role)


def _literal(text: str, height: float, role: Role = "label") -> _Label:
    wide = 1.08 if role == "heading" else 1.0
    w = -(-round(text_width(text, height) * wide * 100, 6) // 1) / 100
    return _Label(TextContent(literal=text), max(w, 0.01), height, role)


@dataclass
class _Node:
    panel: Panel
    level: int
    children: list[_Node] = field(default_factory=lambda: list[_Node]())
    above: list[_Label] = field(default_factory=lambda: list[_Label]())
    """Texts above the row axis outside the panel symbol, the nearest first; `below` likewise."""
    below: list[_Label] = field(default_factory=lambda: list[_Label]())
    way: _Label | None = None
    """Breaker text at the busbar (or on the branch behind a sub-panel)."""
    feed_above: list[_Label] = field(default_factory=lambda: list[_Label]())
    feed_below: list[_Label] = field(default_factory=lambda: list[_Label]())
    gear: list[str] = field(default_factory=lambda: list[str]())
    side: int = 0
    tier: int = 0
    row: int = 0
    lane: float = 0.0
    x: float = 0.0
    y: float = 0.0


def _labels(node: _Node, calc: CalcResult) -> None:
    g = grid()
    h = g.text_height
    p = node.panel
    pr = calc.panels[p.id]
    node.above = [_literal(p.name, g.heading_height, "heading")]
    node.below = [
        _key("riser.panel.load", h, power=num(pr.demand_w / 1000), current=num(pr.current_a)),
        _literal(p.id, g.note_height, "note"),
    ]
    if p.parent is None or p.feeder is None:
        return
    node.gear = ["breaker"]
    sel = calc.selection.items.get(p.id) if calc.selection is not None else None
    if sel is not None and sel.breaker is not None:
        node.way = _key("riser.breaker", h, series=sel.breaker.series, rated=num(sel.breaker.rated_a, 0))
    if sel is not None and sel.cable is not None:
        node.feed_above.append(_key("riser.cable", h, type=sel.cable.type, mm2=f"{sel.cable.mm2:g}"))
    vd = calc.voltage_drop.items.get(p.id) if calc.voltage_drop is not None else None
    length = num(p.feeder.length_m, 1)
    if vd is not None:
        node.feed_below.append(
            _key("riser.length_vd", h, length=length, vd=num(vd.drop_pct), total=num(vd.cumulative_pct))
        )
    else:
        node.feed_below.append(_key("riser.length", h, length=length))
    meter = p.feeder.meter
    if meter is not None and meter.kind != "none":
        node.gear.append("meter")
        node.feed_below.append(_key(f"riser.meter.{meter.kind}", g.note_height, "note", id=meter.id or ""))


def _arrange(root: _Node, n_levels: int) -> dict[tuple[int, int, int], int]:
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
        following: list[_Node] = []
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


def _wide(labels: list[_Label]) -> float:
    return max((lb.width for lb in labels), default=0.0)


def layout_riser(spec: Spec, calc: CalcResult) -> Drawing:
    """Lay out the riser diagram of the whole panel tree on one sheet."""
    g = grid()
    levels = spec.building.levels if spec.building is not None else []
    index = {x.id: i for i, x in enumerate(levels)}
    nodes = {p.id: _Node(panel=p, level=index[p.level] if p.level is not None else 0) for p in spec.panels}
    root = next(n for n in nodes.values() if n.panel.parent is None)
    for p in spec.panels:
        if p.parent is not None:
            nodes[p.parent].children.append(nodes[p.id])
    for n in nodes.values():
        _labels(n, calc)
    n_levels = max(1, len(levels))
    used = _arrange(root, n_levels)
    rows = [max((v for (lv, _, _), v in used.items() if lv == i), default=0) for i in range(n_levels)]

    # Lanes of the root feeders, nearest target outermost; feeders to lower storeys leave downwards,
    # outside the main panel and its texts.
    main = calc.main_devices
    incoming = next((d for d in main.devices if d.role == "incoming"), None) if main is not None else None
    supply = [
        _key(
            "riser.supply",
            g.text_height,
            phases=str(spec.supply.phases),
            voltage=num(spec.supply.voltage_v, 0),
            system=spec.supply.system,
        )
    ]
    if incoming is not None and incoming.device is not None and incoming.rated_a is not None:
        supply.append(_key("riser.breaker", g.text_height, series=incoming.device, rated=num(incoming.rated_a, 0)))
    main_half = g.panel_w / 2 + g.gap * 2 + max(_wide(root.above), _wide(root.below), _wide(supply))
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
    way_len = _wide([c.way for c in root.children if c.way is not None])
    gear_len = 2 * g.gear_h + g.gear_gap
    block = g.busbar + 3 + max(way_len, gear_len) + g.gap

    # Columns outwards: branch texts, panel symbol, panel texts, inner lanes, next column.
    depth = max((n.tier for n in nodes.values()), default=0)
    feed_w: dict[tuple[int, int], float] = {}
    text_w: dict[tuple[int, int], float] = {}
    inner: dict[tuple[int, int], list[_Node]] = {}
    for s in (-1, 1):
        for tier in range(1, depth + 1):
            col = [n for n in nodes.values() if n.side == s and n.tier == tier]
            if not col:
                continue
            gear = (max(len(n.gear) for n in col) * (g.gear_h + g.gear_gap) + 3) if tier > 1 else 0.0
            above = [lb for n in col for lb in ([*n.feed_above, n.way] if tier > 1 and n.way else n.feed_above)]
            feed_w[s, tier] = gear + max(_wide(above), _wide([lb for n in col for lb in n.feed_below])) + 2 * g.gap
            text_w[s, tier] = max(_wide(n.above) for n in col)
            text_w[s, tier] = max(text_w[s, tier], *(_wide(n.below) for n in col)) + 2 * g.gap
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
    notes = ["legend.note.riser_load", *(["legend.note.riser_vd"] if calc.voltage_drop is not None else [])]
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

    items: list[Item] = []

    def text(ref: str, x: float, y: float, lb: _Label, anchor: str = "bl", rotation: int = 0) -> None:
        data = {"ref": ref, "role": lb.role, "x": x, "y": y, "anchor": anchor, "rotation": rotation}
        items.append(Text.model_validate({**data, "height": lb.height, "box_w": lb.width, "content": lb.content}))

    def stack(ref: str, x: float, y: float, above: list[_Label], below: list[_Label], align: str) -> None:
        up, dn = y + 1.4, y - 1.4
        for lb in above:
            text(ref, x, up, lb, "b" + align)
            up += lb.height + 1.4
        for lb in below:
            text(ref, x, dn, lb, "t" + align)
            dn -= lb.height + 1.4

    def wire(ref: str, *pts: tuple[float, float]) -> None:
        path = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
        if len(path) == 2:
            (x1, y1), (x2, y2) = path
            items.append(Line(ref=ref, role="wire", x1=x1, y1=y1, x2=x2, y2=y2))
        elif len(path) > 2:
            items.append(Polyline(ref=ref, role="wire", points=path))

    def node(ref: str, x: float, y: float) -> None:
        items.append(Circle(ref=ref, role="node", cx=x, cy=y, r=0.9))

    fi = g.frame_inset
    for i in range(n_levels):
        if levels and i % 2 == 0:
            items.append(Rect(ref="sheet", role="zone", x=fi, y=base[i], w=width - 2 * fi, h=base[i + 1] - base[i]))
        if levels:
            items.append(Line(ref="sheet", role="grid", x1=fi, y1=base[i], x2=width - fi, y2=base[i]))
            lv = levels[i]
            title = _literal(lv.name, g.heading_height, "heading")
            text(
                "sheet",
                g.margin,
                base[i] + 6.5,
                _Label(title.content, min(title.width, g.level_w), title.height, "heading"),
            )
            if lv.elevation_m is not None:
                sign = "±" if lv.elevation_m == 0 else "+" if lv.elevation_m > 0 else "\u2212"
                text(
                    "sheet",
                    g.margin,
                    base[i] + 2,
                    _literal(f"{sign}{abs(lv.elevation_m):.2f} m", g.note_height, "note"),
                )
    if levels:
        items.append(Line(ref="sheet", role="grid", x1=fi, y1=base[-1], x2=width - fi, y2=base[-1]))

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
            bar = _key("riser.busbar", g.note_height, "note", name=main.busbar, rated=num(main.busbar_rated_a, 0))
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

    # Frame, legend and title block.
    items.append(Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi))
    items += legend_items
    filled = {
        "title": TextContent(key="drawing.title.riser"),
        "scale": TextContent(key="tb.scale.none"),
        "sheet": TextContent(key="tb.sheet_of", args={"page": "1", "pages": "1"}),
    }
    items += title_block(spec, tpl, (width - fi, fi), filled, spec_hash(spec)[:12])
    title = {"drawing": TextContent(key="drawing.title.riser"), "project": TextContent(literal=spec.project.name)}
    return Drawing(
        spec_hash=spec_hash(spec),
        sheet=Sheet(width=width, height=height, title=title),
        symbols=symbols(*used_symbols),
        items=items,
    )
