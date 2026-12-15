# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Riser diagram (kolon şeması) layout: spec + calc -> AGD drawing.

The panel tree is drawn top-down: the root (main) panel at the top, each child one level
lower, siblings side by side on a bus below their parent. A child's feeder is drawn in its
own column: breaker, optional meter, and labels (breaker, cable, length and voltage drop).
Each subtree gets a horizontal interval wide enough for its own items and its children, so
items of different panels never overlap. Grid values come from riser.yaml.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.drawing.io import symbols
from ampergate.drawing.model import Drawing, Item, Line, Rect, Sheet, SymbolRef, Text, TextContent
from ampergate.drawing.textwidth import box_width, text_width
from ampergate.rules.builtin import spec_hash
from ampergate.spec.model import Panel, Spec


class TitleBlock(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    width: float
    height: float
    row: float


class RiserGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    margin: float
    frame_inset: float
    level_height: float
    panel_w: float
    panel_h: float
    bus_offset: float
    breaker_offset: float
    meter_offset: float
    label_x: float
    label_offsets: list[float]
    panel_label_gap: float
    column_gap: float
    supply_height: float
    text_height: float
    title_text_height: float
    title_block: TitleBlock


@cache
def grid() -> RiserGrid:
    text = files("ampergate.layout").joinpath("riser.yaml").read_text(encoding="utf-8")
    return RiserGrid.model_validate(cast(object, yaml.safe_load(text)))


def num(value: float, decimals: int = 2) -> str:
    """Fixed decimals for labels (layout formats numbers; AGD args are strings)."""
    return f"{value:.{decimals}f}"


@dataclass
class _Label:
    content: TextContent
    width: float


def _key(key: str, height: float, **args: str) -> _Label:
    return _Label(TextContent(key=key, args=dict(args)), box_width(key, height, **args))


def _literal(text: str, height: float) -> _Label:
    w = -(-round(text_width(text, height) * 100, 6) // 1) / 100
    return _Label(TextContent(literal=text), max(w, 0.01))


@dataclass
class _Node:
    panel: Panel
    depth: int
    children: list[_Node] = field(default_factory=lambda: list[_Node]())
    panel_labels: list[_Label] = field(default_factory=lambda: list[_Label]())
    feeder_labels: list[_Label] = field(default_factory=lambda: list[_Label]())
    left: float = 0.0
    right: float = 0.0
    width: float = 0.0
    x: float = 0.0


def _labels(node: _Node, spec: Spec, calc: CalcResult) -> None:
    g = grid()
    h = g.text_height
    p = node.panel
    pr = calc.panels[p.id]
    node.panel_labels = [
        _literal(f"{p.name} ({p.id})", h),
        _key("riser.panel.load", h, power=num(pr.demand_w / 1000), current=num(pr.current_a)),
    ]
    if p.parent is None or p.feeder is None:
        return
    sel = calc.selection.items.get(p.id) if calc.selection is not None else None
    if sel is not None and sel.breaker is not None:
        node.feeder_labels.append(
            _key("riser.breaker", h, series=sel.breaker.series, rated=num(sel.breaker.rated_a, 0))
        )
    if sel is not None and sel.cable is not None:
        node.feeder_labels.append(_key("riser.cable", h, type=sel.cable.type, mm2=f"{sel.cable.mm2:g}"))
    vd = calc.voltage_drop.items.get(p.id) if calc.voltage_drop is not None else None
    length = num(p.feeder.length_m, 1)
    if vd is not None:
        node.feeder_labels.append(
            _key("riser.length_vd", h, length=length, vd=num(vd.drop_pct), total=num(vd.cumulative_pct))
        )
    else:
        node.feeder_labels.append(_key("riser.length", h, length=length))
    meter = p.feeder.meter
    if meter is not None and meter.kind != "none":
        node.feeder_labels.append(_key(f"riser.meter.{meter.kind}", h, id=meter.id or ""))


def _measure(node: _Node) -> None:
    """Own extent left/right of the panel axis and the subtree interval width."""
    g = grid()
    half = g.panel_w / 2
    right = half + g.panel_label_gap + max(lb.width for lb in node.panel_labels)
    if node.feeder_labels:
        right = max(right, g.label_x + max(lb.width for lb in node.feeder_labels))
    node.left = half
    node.right = right
    for child in node.children:
        _measure(child)
    own = node.left + node.right + g.column_gap
    kids = sum(c.width for c in node.children)
    node.width = max(own, kids)


def _place(node: _Node, start: float) -> None:
    g = grid()
    kids = sum(c.width for c in node.children)
    own = node.left + node.right + g.column_gap
    if kids >= own:
        x = start
        for child in node.children:
            _place(child, x)
            x += child.width
        lo, hi = node.children[0].x, node.children[-1].x
        center = (lo + hi) / 2
        # Keep the own extent inside the interval.
        node.x = min(max(center, start + node.left), start + node.width - node.right - g.column_gap)
    else:
        node.x = start + node.left + (node.width - own) / 2
        x = start + (node.width - kids) / 2
        for child in node.children:
            _place(child, x)
            x += child.width


def layout_riser(spec: Spec, calc: CalcResult) -> Drawing:
    """Lay out the riser diagram of the whole panel tree on one sheet."""
    g = grid()
    nodes = {p.id: _Node(panel=p, depth=0) for p in spec.panels}
    root: _Node | None = None
    for p in spec.panels:
        if p.parent is None:
            root = nodes[p.id]
        else:
            nodes[p.parent].children.append(nodes[p.id])
    assert root is not None

    def depth(n: _Node, d: int) -> int:
        n.depth = d
        return max([d, *(depth(c, d + 1) for c in n.children)])

    max_depth = depth(root, 0)
    for n in nodes.values():
        _labels(n, spec, calc)
    _measure(root)
    _place(root, g.margin)
    tb = g.title_block
    width = max(g.margin * 2 + root.width, tb.width + 2 * g.margin)
    top_pad = g.margin + g.supply_height + g.text_height * 2
    height = top_pad + max_depth * g.level_height + g.panel_h + g.text_height * 3 + tb.height + 2 * g.margin

    def y_of(offset_from_top: float) -> float:
        return height - offset_from_top

    items: list[Item] = []
    h = g.text_height

    def text(ref: str, x: float, y: float, label: _Label, anchor: str = "bl", height_mm: float = h) -> None:
        items.append(
            Text.model_validate(
                {
                    "ref": ref,
                    "role": "label",
                    "x": x,
                    "y": y,
                    "anchor": anchor,
                    "height": height_mm,
                    "box_w": label.width,
                    "content": label.content,
                }
            )
        )

    for n in nodes.values():
        pid = n.panel.id
        top = top_pad + n.depth * g.level_height
        items.append(SymbolRef(ref=pid, role="device", name="panel", x=n.x, y=y_of(top + g.panel_h)))
        lx = n.x + g.panel_w / 2 + g.panel_label_gap
        for i, lb in enumerate(n.panel_labels):
            text(pid, lx, y_of(top + 4 + i * (h + 2)), lb)
        if n.children:
            bus = top + g.bus_offset
            xs = [c.x for c in n.children]
            items.append(Line(ref=pid, role="wire", x1=n.x, y1=y_of(top + g.panel_h), x2=n.x, y2=y_of(bus)))
            items.append(Line(ref=pid, role="wire", x1=min([*xs, n.x]), y1=y_of(bus), x2=max([*xs, n.x]), y2=y_of(bus)))
            for c in n.children:
                _feeder(items, c, bus, top + g.level_height, y_of, text)
    # Supply above the root.
    rtop = top_pad
    items.append(
        Line(ref=root.panel.id, role="wire", x1=root.x, y1=y_of(rtop - g.supply_height), x2=root.x, y2=y_of(rtop))
    )
    supply = _key(
        "riser.supply",
        h,
        phases=str(spec.supply.phases),
        voltage=num(spec.supply.voltage_v, 0),
        system=spec.supply.system,
    )
    text(root.panel.id, root.x + g.label_x, y_of(rtop - g.supply_height + h), supply)
    # Frame and title block.
    fi = g.frame_inset
    items.append(Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi))
    tx = width - fi - tb.width
    items.append(Rect(ref="sheet", role="frame", x=tx, y=fi, w=tb.width, h=tb.height))
    th = g.title_text_height
    title_rows = [
        (_key("drawing.title.riser", th), th),
        (_key("drawing.title.project", h, name=spec.project.name), h),
        (_key("drawing.title.hash", h, hash=spec_hash(spec)[:12]), h),
        (_key("drawing.title.draft", h), h),
    ]
    for i, (lb, hh) in enumerate(title_rows):
        lb = _Label(lb.content, min(lb.width, tb.width - 4)) if lb.width > tb.width - 4 else lb
        text("sheet", tx + 2, fi + tb.height - (i + 1) * tb.row + 2, lb, height_mm=hh)
    title = {"drawing": TextContent(key="drawing.title.riser"), "project": TextContent(literal=spec.project.name)}
    return Drawing(
        spec_hash=spec_hash(spec),
        sheet=Sheet(width=width, height=height, title=title),
        symbols=symbols("panel", "breaker", "meter"),
        items=items,
    )


def _feeder(
    items: list[Item],
    n: _Node,
    bus: float,
    child_top: float,
    yf: Callable[[float], float],
    tf: Callable[[str, float, float, _Label], None],
) -> None:
    """Feeder of panel `n` from its parent's bus down to its panel: wire, breaker, meter, labels."""
    g = grid()
    pid = n.panel.id
    level_top = child_top - g.level_height
    items.append(Line(ref=pid, role="wire", x1=n.x, y1=yf(bus), x2=n.x, y2=yf(child_top)))
    if n.panel.feeder is not None:
        items.append(SymbolRef(ref=pid, role="device", name="breaker", x=n.x, y=yf(level_top + g.breaker_offset)))
        meter = n.panel.feeder.meter
        if meter is not None and meter.kind != "none":
            items.append(SymbolRef(ref=pid, role="device", name="meter", x=n.x, y=yf(level_top + g.meter_offset)))
    for i, lb in enumerate(n.feeder_labels):
        tf(pid, n.x + g.label_x, yf(level_top + g.label_offsets[i]), lb)
