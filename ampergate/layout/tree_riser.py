# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Riser sheet by storeys shared by weak-current (D-082) and plumbing (D-090) risers (D-102).

The head stands in its storey; one common trunk runs from it up and down through the building and
every panel space branches off left or right in its own storey, as in the power riser (D-100).
Spaces behind another space hang on a trunk of their own in a further column. Symbols are centred
boxes, so a branch can leave on the far side. Grid: tree_riser.yaml.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.drawing.io import symbol_library
from ampergate.drawing.model import Drawing, TextContent
from ampergate.layout.legend import legend
from ampergate.layout.parts import Canvas, Label, finish, storey_bands, widest
from ampergate.layout.riser import Node, arrange
from ampergate.layout.template import block_height, fit_sheet, load_template
from ampergate.spec.model import Spec


class TreeGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    margin: float
    frame_inset: float
    level_w: float
    row_height: float
    row_max: float
    branch_extra_max: float
    empty_level: float
    head_block: float
    trunk_gap: float
    lane_gap: float
    gap: float
    strip_gap: float
    text_height: float
    heading_height: float
    note_height: float


@dataclass(frozen=True)
class TreeEntry:
    """What to draw for one panel space: symbol, texts beside it and texts on its branch."""

    symbol: str
    above: list[Label]
    below: list[Label]
    feed_above: list[Label] = field(default_factory=lambda: list[Label]())
    feed_below: list[Label] = field(default_factory=lambda: list[Label]())


@cache
def grid() -> TreeGrid:
    text = files("ampergate.layout").joinpath("tree_riser.yaml").read_text(encoding="utf-8")
    return TreeGrid.model_validate(cast(object, yaml.safe_load(text)))


def _half(symbol: str) -> float:
    """Half the height of a centred symbol, from its `out` port."""
    return symbol_library()[symbol].ports["out"][1]


def tree_sheet(
    spec: Spec, head: str, entries: dict[str, TreeEntry], notes: list[TextContent], name: TextContent
) -> Drawing:
    """`entries` holds the head and every space below it to draw, parents included, by panel id."""
    g = grid()
    levels = spec.building.levels if spec.building is not None else []
    index = {x.id: i for i, x in enumerate(levels)}
    nodes: dict[str, Node] = {}
    for p in spec.panels:
        if p.id in entries:
            e = entries[p.id]
            level = index[p.level] if p.level is not None else 0
            nodes[p.id] = Node(panel=p, level=level, above=e.above, below=e.below)
            nodes[p.id].feed_above, nodes[p.id].feed_below = e.feed_above, e.feed_below
    root = nodes[head]
    for n in nodes.values():
        if n is not root:
            nodes[n.panel.parent or ""].children.append(n)
    n_levels = max(1, len(levels))
    used = arrange(root)
    rows = [max((v for (lv, _, _), v in used.items() if lv == i), default=0) for i in range(n_levels)]

    # Column widths outwards from the trunk.
    def of(s: int, tier: int) -> list[Node]:
        return [n for n in nodes.values() if n.side == s and n.tier == tier]

    depth = max(n.tier for n in nodes.values())
    size = 2 * max(_half(e.symbol) for e in entries.values())
    feed_w: dict[tuple[int, int], float] = {}
    text_w: dict[tuple[int, int], float] = {}
    for s in (-1, 1):
        for tier in range(1, depth + 1):
            col = of(s, tier)
            if col:
                feed_w[s, tier] = max(widest([*n.feed_above, *n.feed_below]) for n in col) + 2 * g.gap + g.trunk_gap
                behind = g.lane_gap * sum(1 for n in col if n.children)
                text_w[s, tier] = max(widest([*n.above, *n.below]) for n in col) + 2 * g.gap + behind
    head_half = size / 2 + 2 * g.gap + widest([*root.above, *root.below])

    def extent(s: int) -> float:
        return max(sum(feed_w[k] + size + text_w[k] for k in feed_w if k[0] == s), head_half if s > 0 else size)

    # Sheet.
    tpl = load_template(spec.project.template)
    strip = block_height(spec, tpl)
    weights = sum(rows)
    fixed = g.head_block + sum(g.empty_level for i, r in enumerate(rows) if r == 0 and i != root.level)
    names = list(dict.fromkeys([entries[head].symbol, *(e.symbol for e in entries.values())]))
    lx = g.margin + 2
    legend_items, legend_w = legend(names, notes, lx, g.frame_inset + strip - 3, strip - 5)
    need_w = 2 * g.margin + g.level_w + extent(-1) + extent(1)
    width, height = fit_sheet(
        tpl,
        max(need_w, lx + legend_w + 10 + tpl.title_block.width + g.frame_inset),
        fixed + weights * g.row_height + strip + g.strip_gap + 2 * g.margin,
    )
    free_h = height - fixed - strip - g.strip_gap - 2 * g.margin
    row_h = min(g.row_max, free_h / weights) if weights else g.row_height
    spare = free_h - weights * row_h
    sides = [s for s in (-1, 1) if (s, 1) in feed_w]
    for s in sides:
        feed_w[s, 1] += min(g.branch_extra_max, max(0.0, width - need_w) / len(sides))
    slack = max(0.0, width - (2 * g.margin + g.level_w + extent(-1) + extent(1)))
    cx = g.margin + g.level_w + extent(-1) + slack / 2
    extra = spare / n_levels if levels else 0.0
    base: list[float] = []
    y = g.margin + strip + g.strip_gap + (0.0 if levels else spare / 2)
    for i, r in enumerate(rows):
        base.append(y)
        y += extra + r * row_h + (g.head_block if i == root.level else (g.empty_level if r == 0 else 0.0))
    base.append(y)

    # Positions: the head at the foot of its storey, spaces of the same storey above it.
    root.x, root.y = cx, base[root.level] + g.head_block / 2
    for n in nodes.values():
        if n is not root:
            shift = (g.head_block if n.level == root.level else 0.0) + extra / 2
            n.y = base[n.level] + shift + (n.row + 0.5) * row_h
    lanes: dict[str, float] = {head: cx}
    for s in sides:
        at = 0.0
        for tier in range(1, depth + 1):
            col = of(s, tier)
            if not col:
                break
            for n in col:
                n.x = cx + s * (at + feed_w[s, tier] + size / 2)
            at += feed_w[s, tier] + size + text_w[s, tier]
            # Every space that feeds others has a trunk of its own behind the column's texts.
            feeding = [n for n in col if n.children]
            for k, n in enumerate(feeding):
                lanes[n.panel.id] = cx + s * (at - (len(feeding) - 1 - k) * g.lane_gap)

    canvas = Canvas()
    fi = g.frame_inset
    storey_bands(canvas, levels, base, (fi, width - fi), g.margin, g.level_w, g.heading_height, g.note_height)
    canvas.symbol(head, entries[head].symbol, root.x, root.y)
    canvas.stack(head, cx + size / 2 + g.gap, root.y, root.above, root.below, "l")
    for q in nodes.values():
        if not q.children:
            continue
        # The common trunk of q's branches, from q to the farthest branch each way.
        pid, x, half = q.panel.id, lanes[q.panel.id], _half(entries[q.panel.id].symbol)
        ys = [c.y for c in q.children]
        if q is root:
            for d, end in ((1, max(ys)), (-1, min(ys))):
                if d * (end - q.y) > 0:
                    canvas.wire(pid, (x, q.y + d * half), (x, end), role="bus")
        else:
            lo, hi = min([*ys, q.y]), max([*ys, q.y])
            canvas.wire(pid, (q.x + q.side * half, q.y), (x, q.y))
            if hi > lo:
                canvas.wire(pid, (x, lo), (x, hi), role="bus")
        for y in sorted({c.y for c in q.children}):
            if q is root or len(q.children) > 1 or y != q.y:
                canvas.node(pid, x, y)
    for pid, n in nodes.items():
        if n is root:
            continue
        s, half = n.side, _half(entries[pid].symbol)
        align = "l" if s > 0 else "r"
        canvas.wire(pid, (lanes[n.panel.parent or ""], n.y), (n.x - s * half, n.y))
        canvas.symbol(pid, entries[pid].symbol, n.x, n.y)
        canvas.stack(pid, n.x + s * (size / 2 + g.gap), n.y, n.above, n.below, align)
        canvas.stack(pid, n.x - s * (size / 2 + g.gap), n.y, n.feed_above, n.feed_below, "r" if s > 0 else "l")
    canvas.items += legend_items
    return finish(spec, canvas, (width, height), name, fi, names)
