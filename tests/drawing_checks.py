# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Checks every diagram has to hold: nothing overlaps and no wire runs through a text or symbol."""

from __future__ import annotations

from itertools import combinations, pairwise

from ampergate.drawing.describe import Box, item_box
from ampergate.drawing.model import Drawing, Line, Polyline, SymbolRef, Text


def crosses(a: Box, b: Box) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def segments(d: Drawing) -> list[tuple[str, Box]]:
    out: list[tuple[str, Box]] = []
    for i in d.items:
        if isinstance(i, Line) and i.role in ("wire", "bus"):
            out.append((i.ref, item_box(i, d)))
        elif isinstance(i, Polyline):
            for (x1, y1), (x2, y2) in pairwise(i.points):
                out.append((i.ref, (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))))
    return out


def check_overlaps(d: Drawing) -> None:
    boxes = [(i, item_box(i, d)) for i in d.items if isinstance(i, SymbolRef | Text)]
    for (ia, a), (ib, b) in combinations(boxes, 2):
        assert not crosses(a, b), (ia, ib)


def check_wires(d: Drawing) -> None:
    """A wire may touch the symbols of its own element, nothing else."""
    segs = segments(d)
    for i in d.items:
        if not isinstance(i, SymbolRef | Text):
            continue
        x0, y0, x1, y1 = item_box(i, d)
        for ref, (a0, b0, a1, b1) in segs:
            if isinstance(i, SymbolRef) and ref == i.ref:
                continue
            hit = a0 < x1 - 0.01 and a1 > x0 + 0.01 and b0 < y1 - 0.01 and b1 > y0 + 0.01
            assert not hit, (ref, i)


def check_inside(d: Drawing) -> None:
    for i in d.items:
        x0, y0, x1, y1 = item_box(i, d)
        assert x0 >= 0 and y0 >= 0 and x1 <= d.sheet.width and y1 <= d.sheet.height, i


def check_no_shared_lines(d: Drawing, parent: dict[str, str | None]) -> None:
    """Wires of different panels may cross at a point but never run on top of each other."""
    for (ra, a), (rb, b) in combinations(segments(d), 2):
        if ra == rb or parent[ra] == rb or parent[rb] == ra:
            continue
        same_h = a[1] == a[3] == b[1] == b[3] and min(a[2], b[2]) - max(a[0], b[0]) > 0.01
        same_v = a[0] == a[2] == b[0] == b[2] and min(a[3], b[3]) - max(a[1], b[1]) > 0.01
        assert not (same_h or same_v), (ra, rb)
