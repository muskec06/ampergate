# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Short text description of an AGD drawing for agents and reviewers (at most 40 lines)."""

from __future__ import annotations

import math
from collections import Counter

from ampergate.drawing.model import (
    ROLE_ORDER,
    SHEET_REF,
    Arc,
    Circle,
    Drawing,
    Item,
    Line,
    Polyline,
    Rect,
    SymbolDef,
    SymbolRef,
    Table,
    Text,
)
from ampergate.drawing.textwidth import block_h, text_width, wrap

MAX_LINES = 40
Box = tuple[float, float, float, float]

_ANCHOR_X = {"l": 0.0, "c": 0.5, "r": 1.0}
_ANCHOR_Y = {"b": 0.0, "m": 0.5, "t": 1.0}


def _rotate(x: float, y: float, deg: int) -> tuple[float, float]:
    a = math.radians(deg)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def _symbol_box(item: SymbolRef, sym: SymbolDef) -> Box:
    pts: list[tuple[float, float]] = []
    for s in sym.shapes:
        if s.type == "line":
            pts += [(s.x1, s.y1), (s.x2, s.y2)]
        elif s.type == "polyline":
            pts += list(s.points)
        elif s.type == "rect":
            pts += [(s.x, s.y), (s.x + s.w, s.y + s.h)]
        else:
            pts += [(s.cx - s.r, s.cy - s.r), (s.cx + s.r, s.cy + s.r)]
    moved = [_rotate(x, y, item.rotation) for x, y in pts]
    xs = [item.x + x for x, _ in moved]
    ys = [item.y + y for _, y in moved]
    return min(xs), min(ys), max(xs), max(ys)


def item_box(item: Item, drawing: Drawing) -> Box:
    """Bounding box (x0, y0, x1, y1) in mm; arcs and circles use the full circle."""
    if isinstance(item, Line):
        return min(item.x1, item.x2), min(item.y1, item.y2), max(item.x1, item.x2), max(item.y1, item.y2)
    if isinstance(item, Polyline):
        xs, ys = [p[0] for p in item.points], [p[1] for p in item.points]
        return min(xs), min(ys), max(xs), max(ys)
    if isinstance(item, Rect):
        return item.x, item.y, item.x + item.w, item.y + item.h
    if isinstance(item, Circle | Arc):
        return item.cx - item.r, item.cy - item.r, item.cx + item.r, item.cy + item.r
    if isinstance(item, Text):
        w, h = (item.box_w, item.height) if item.rotation == 0 else (item.height, item.box_w)
        x0 = item.x - _ANCHOR_X[item.anchor[1]] * w
        h = block_h(item.lines, h) if item.lines > 1 else h
        y0 = item.y - _ANCHOR_Y[item.anchor[0]] * h
        return x0, y0, x0 + w, y0 + h
    if isinstance(item, SymbolRef):
        return _symbol_box(item, drawing.symbols[item.name])
    assert isinstance(item, Table)
    w = sum(c.width for c in item.columns)
    return item.x, item.y - item.row_height * (len(item.rows) + 1), item.x + w, item.y


def _fmt(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def _overflow(drawing: Drawing) -> list[str]:
    """Literal texts whose estimated width exceeds their reserved box."""
    out: list[str] = []
    for item in drawing.items:
        if isinstance(item, Text) and item.content.literal is not None:
            parts = wrap(item.content.literal, item.height, item.box_w) if item.lines > 1 else [item.content.literal]
            need = max(text_width(p, item.height) for p in parts) if len(parts) <= item.lines else float("inf")
            if need > item.box_w + 1e-9:
                out.append(f"{item.ref} ({_fmt(need)} > {_fmt(item.box_w)} mm)")
    return out


def describe(drawing: Drawing, spec_ids: set[str] | None = None) -> str:
    """Sheet, counts by role, type and symbol, bounding box, refs not in the spec, text overflow."""
    lines = [
        f"AGD v{drawing.version} sheet {_fmt(drawing.sheet.width)} x {_fmt(drawing.sheet.height)} mm",
        f"spec hash: {drawing.spec_hash or '-'}",
        f"title fields: {', '.join(sorted(drawing.sheet.title)) or '-'}",
        f"items: {len(drawing.items)}",
    ]
    roles = Counter(i.role for i in drawing.items)
    lines.append("by role: " + ", ".join(f"{r} {roles[r]}" for r in ROLE_ORDER if roles[r]))
    types = Counter(i.type for i in drawing.items)
    lines.append("by type: " + ", ".join(f"{k} {types[k]}" for k in sorted(types)))
    syms = Counter(i.name for i in drawing.items if isinstance(i, SymbolRef))
    lines.append("by symbol: " + (", ".join(f"{k} {syms[k]}" for k in sorted(syms)) or "-"))
    if drawing.items:
        boxes = [item_box(i, drawing) for i in drawing.items]
        bx = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
        lines.append(f"bounding box: ({_fmt(bx[0])}, {_fmt(bx[1])}) - ({_fmt(bx[2])}, {_fmt(bx[3])}) mm")
        outside = bx[0] < 0 or bx[1] < 0 or bx[2] > drawing.sheet.width or bx[3] > drawing.sheet.height
        lines.append(f"inside sheet: {'no' if outside else 'yes'}")
    refs = sorted({i.ref for i in drawing.items} - {SHEET_REF})
    lines.append(f"refs: {len(refs)}")
    if spec_ids is not None:
        missing = [r for r in refs if r not in spec_ids]
        lines.append(f"refs not in spec: {', '.join(missing) if missing else 'none'}")
    over = _overflow(drawing)
    lines.append(f"text over box: {', '.join(over) if over else 'none'}")
    if len(lines) > MAX_LINES:
        lines = [*lines[: MAX_LINES - 1], f"... {len(lines) - MAX_LINES + 1} more lines"]
    return "\n".join(line[:200] for line in lines) + "\n"
