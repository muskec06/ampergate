# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Symbol legend: every symbol used on a sheet with its name, in columns."""

from __future__ import annotations

from ampergate.drawing.io import symbol_library
from ampergate.drawing.model import Item, SymbolRef, Text, TextContent
from ampergate.drawing.textwidth import box_width
from ampergate.layout.template import BOLD

ROW = 15.0
SYMBOL_W = 24.0
TEXT = 2.5
HEADING = 3.0


def _extent(name: str) -> tuple[float, float, float, float]:
    """(x0, y0, x1, y1) of a symbol's shapes in local coordinates."""
    xs: list[float] = []
    ys: list[float] = []
    for s in symbol_library()[name].shapes:
        if s.type == "line":
            xs += [s.x1, s.x2]
            ys += [s.y1, s.y2]
        elif s.type == "polyline":
            xs += [p[0] for p in s.points]
            ys += [p[1] for p in s.points]
        elif s.type == "rect":
            xs += [s.x, s.x + s.w]
            ys += [s.y, s.y + s.h]
        else:
            xs += [s.cx - s.r, s.cx + s.r]
            ys += [s.cy - s.r, s.cy + s.r]
    return min(xs), min(ys), max(xs), max(ys)


def legend(names: list[str], notes: list[TextContent], x: float, top: float, height: float) -> tuple[list[Item], float]:
    """Legend items with the top-left corner at (x, top), filling columns of `height`; and its width.
    `names` are symbols (text key `legend.<name>`), `notes` are set below the symbols."""
    items: list[Item] = []

    def text(role: str, content: TextContent, tx: float, ty: float, h: float, anchor: str) -> float:
        assert content.key is not None
        w = round(box_width(content.key, h, **content.args) * (BOLD if role == "heading" else 1), 2)
        data = {"ref": "sheet", "role": role, "x": tx, "y": ty, "anchor": anchor, "height": h, "box_w": w}
        items.append(Text.model_validate({**data, "content": content}))
        return w

    text("heading", TextContent(key="legend.title"), x, top, HEADING, "tl")
    notes_h = len(notes) * (TEXT + 1.6) + (2 if notes else 0)
    rows = max(1, int((height - HEADING - 3 - notes_h) // ROW))
    col_x, widest, right = x, 0.0, x
    for i, name in enumerate(names):
        if i > 0 and i % rows == 0:
            col_x += SYMBOL_W + widest + 8
            widest = 0.0
        cy = top - HEADING - 3 - (i % rows + 0.5) * ROW
        x0, y0, x1, y1 = _extent(name)
        items.append(
            SymbolRef(
                ref="sheet", role="device", name=name, x=col_x + SYMBOL_W / 2 - 2 - (x0 + x1) / 2, y=cy - (y0 + y1) / 2
            )
        )
        widest = max(widest, text("label", TextContent(key=f"legend.{name}"), col_x + SYMBOL_W, cy, TEXT, "ml"))
        right = max(right, col_x + SYMBOL_W + widest)
    base = top - HEADING - 3 - min(rows, len(names)) * ROW - 2
    for i, note in enumerate(notes):
        w = text("note", note, x, base - i * (TEXT + 1.6), TEXT, "tl")
        right = max(right, x + w)
    return items, right - x
