# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""AGD -> SVG (stdlib only). Units mm via viewBox; AGD y-up is flipped to SVG y-down.

Every AGD item becomes exactly one top-level element with `data-ref`. Symbols are
`<symbol>` definitions placed with `<use>`. Text is resolved through i18n at render time,
drawn with font-size = text height and the baseline at `style.text.baseline` x height above
the box bottom; when the own width estimate exceeds the reserved box, `textLength` squeezes
it into the box.
"""

from __future__ import annotations

import math
from xml.sax.saxutils import escape, quoteattr

from ampergate.drawing.io import normalize
from ampergate.drawing.lines import single_lines
from ampergate.drawing.model import (
    ROLE_ORDER,
    Arc,
    ArcShape,
    Circle,
    CircleShape,
    Drawing,
    Item,
    Line,
    LineShape,
    Polyline,
    PolylineShape,
    Rect,
    RectShape,
    Shape,
    SymbolRef,
    Table,
    Text,
    TextContent,
)
from ampergate.drawing.textwidth import text_width
from ampergate.i18n import t
from ampergate.render.style import Style, default_style

_ANCHOR = {"l": ("start", 0.0), "c": ("middle", 0.5), "r": ("end", 1.0)}
_VALIGN = {"b": 0.0, "m": 0.5, "t": 1.0}


def n(v: float) -> str:
    """Number with at most 2 decimals, no trailing zeros, no negative zero."""
    text = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def text_of(content: TextContent, lang: str) -> str:
    if content.literal is not None:
        return content.literal
    assert content.key is not None
    return t(content.key, lang, **content.args)


class _Svg:
    def __init__(self, drawing: Drawing, lang: str, style: Style) -> None:
        self.d = drawing
        self.lang = lang
        self.style = style
        self.h = drawing.sheet.height
        self.text_fill = style.text.fill

    def y(self, v: float) -> float:
        return self.h - v

    # Shapes in local symbol coordinates (y negated) or sheet coordinates (y flipped).
    def shape(self, s: Shape | Item, fy: float, sign: float, attrs: str = "") -> str:
        def yy(v: float) -> str:
            return n(fy + sign * v)

        if isinstance(s, LineShape):
            return f'<line{attrs} x1="{n(s.x1)}" y1="{yy(s.y1)}" x2="{n(s.x2)}" y2="{yy(s.y2)}"/>'
        if isinstance(s, PolylineShape):
            pts = " ".join(f"{n(x)},{yy(y)}" for x, y in s.points)
            tag = "polygon" if s.closed else "polyline"
            return f'<{tag}{attrs} points="{pts}"/>'
        if isinstance(s, RectShape):
            top = s.y + s.h if sign < 0 else s.y
            return f'<rect{attrs} x="{n(s.x)}" y="{yy(top)}" width="{n(s.w)}" height="{n(s.h)}"/>'
        if isinstance(s, CircleShape):
            return f'<circle{attrs} cx="{n(s.cx)}" cy="{yy(s.cy)}" r="{n(s.r)}"/>'
        assert isinstance(s, ArcShape)
        a0, a1 = math.radians(s.start_deg), math.radians(s.end_deg)
        sweep = (s.end_deg - s.start_deg) % 360 or 360
        x0, y0 = s.cx + s.r * math.cos(a0), s.cy + s.r * math.sin(a0)
        x1, y1 = s.cx + s.r * math.cos(a1), s.cy + s.r * math.sin(a1)
        large = 1 if sweep > 180 else 0
        # y flip turns counter-clockwise into SVG sweep-flag 0.
        return f'<path{attrs} d="M {n(x0)} {yy(y0)} A {n(s.r)} {n(s.r)} 0 {large} 0 {n(x1)} {yy(y1)}"/>'

    def text_el(self, attrs: str, x: float, y: float, w: float, h: float, align: str, value: str, rot: int) -> str:
        """Text in a box: x, y = box lower-left (sheet coords), w x h box, align l/c/r."""
        anchor, frac = _ANCHOR[align]
        tx = x + frac * w
        ty = y + self.style.text.baseline * h
        fit = f' fill="{self.text_fill}" stroke="none"'
        if text_width(value, h) > w + 1e-9:
            fit += f' textLength="{n(w)}" lengthAdjust="spacingAndGlyphs"'
        if rot == 90:
            # Rotated box: the run goes up from the box bottom; position along the rotated axis.
            return (
                f'<text{attrs} transform="translate({n(x + (1 - self.style.text.baseline) * h)},{n(self.y(y))}) '
                f'rotate(-90)" x="{n(frac * w)}" y="0" font-size="{n(h)}" text-anchor="{anchor}"{fit}>'
                f"{escape(value)}</text>"
            )
        return (
            f'<text{attrs} x="{n(tx)}" y="{n(self.y(ty))}" font-size="{n(h)}" text-anchor="{anchor}"{fit}>'
            f"{escape(value)}</text>"
        )

    def item(self, item: Item) -> str:
        ref = f" data-ref={quoteattr(item.ref)}"
        if isinstance(item, Line | Polyline | Rect | Circle | Arc):
            return self.shape(item, self.h, -1, ref)
        if isinstance(item, SymbolRef):
            return (
                f'<use{ref} href="#sym-{item.name}" '
                f'transform="translate({n(item.x)},{n(self.y(item.y))}) rotate({-item.rotation})"/>'
            )
        if isinstance(item, Text) and item.lines > 1:
            return "".join(self.item(one) for one in single_lines(item, text_of(item.content, self.lang)))
        if isinstance(item, Text):
            w, h = (item.box_w, item.height) if item.rotation == 0 else (item.height, item.box_w)
            x0 = item.x - _ANCHOR[item.anchor[1]][1] * w
            y0 = item.y - _VALIGN[item.anchor[0]] * h
            if item.rotation == 90:
                return self.text_el(
                    ref, x0, y0, item.box_w, item.height, item.anchor[1], text_of(item.content, self.lang), 90
                )
            return self.text_el(ref, x0, y0, w, h, item.anchor[1], text_of(item.content, self.lang), 0)
        assert isinstance(item, Table)
        return self.table(item, ref)

    def table(self, tb: Table, ref: str) -> str:
        pad = self.style.text.cell_padding
        rows = [[c.header for c in tb.columns], *tb.rows]
        width = sum(c.width for c in tb.columns)
        bottom = tb.y - tb.row_height * len(rows)
        box = f'<rect x="{n(tb.x)}" y="{n(self.y(tb.y))}" width="{n(width)}"'
        parts = [
            f'{box} height="{n(tb.row_height)}" fill="{self.style.text.table_header_fill}" stroke="none"/>',
            *(
                f'<rect x="{n(tb.x)}" y="{n(self.y(tb.y - (r + 1) * tb.row_height))}" width="{n(width)}" '
                f'height="{n(tb.row_height)}" fill="{self.style.text.table_strong_fill}" stroke="none"/>'
                for r in tb.strong
            ),
            f'{box} height="{n(tb.y - bottom)}"/>',
        ]
        for r in range(1, len(rows)):
            yy = self.y(tb.y - r * tb.row_height)
            parts.append(f'<line x1="{n(tb.x)}" y1="{n(yy)}" x2="{n(tb.x + width)}" y2="{n(yy)}"/>')
        x = tb.x
        for c in tb.columns[:-1]:
            x += c.width
            parts.append(f'<line x1="{n(x)}" y1="{n(self.y(tb.y))}" x2="{n(x)}" y2="{n(self.y(bottom))}"/>')
        for r, row in enumerate(rows):
            row_bottom = tb.y - (r + 1) * tb.row_height
            y0 = row_bottom + (tb.row_height - tb.text_height) / 2
            x = tb.x
            bold = ' font-weight="700"' if r == 0 or r - 1 in tb.strong else ""
            for c, cell in zip(tb.columns, row, strict=True):
                w = max(c.width - 2 * pad, 0.01)
                value = text_of(cell, self.lang)
                parts.append(self.text_el(bold, x + pad, y0, w, tb.text_height, c.align, value, 0))
                x += c.width
        return f"<g{ref}>" + "".join(parts) + "</g>"

    def render(self) -> str:
        st = self.style
        w = self.d.sheet.width
        out = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{n(w)}mm" height="{n(self.h)}mm" '
            f'viewBox="0 0 {n(w)} {n(self.h)}" lang="{self.lang}">',
        ]
        title = "; ".join(f"{k}: {text_of(v, self.lang)}" for k, v in sorted(self.d.sheet.title.items()))
        out.append(f"<desc>{escape(title)}</desc>")
        if self.d.symbols:
            out.append("<defs>")
            for name, sym in sorted(self.d.symbols.items()):
                body = "".join(self.shape(s, 0.0, -1) for s in sym.shapes)
                out.append(f'<symbol id="sym-{name}" overflow="visible">{body}</symbol>')
            out.append("</defs>")
        out.append(f'<rect width="100%" height="100%" fill="{st.background}"/>')
        for role in ROLE_ORDER:
            items = [i for i in self.d.items if i.role == role]
            if not items:
                continue
            rs = st.roles[role]
            self.text_fill = rs.text or st.text.fill
            paint = f'stroke="{rs.stroke}" stroke-width="{n(rs.width)}" fill="none"'
            if rs.fill is not None:
                paint = f'stroke="none" fill="{rs.fill}"'
            if rs.dash:
                paint += f' stroke-dasharray="{" ".join(n(v) for v in rs.dash)}"'
            if rs.bold:
                paint += ' font-weight="700"'
            cap = "butt" if rs.dash else "round"
            out.append(
                f'<g data-role="{role}" {paint} stroke-linecap="{cap}" font-family={quoteattr(st.text.font_family)}>'
            )
            out.extend(self.item(i) for i in items)
            out.append("</g>")
        out.append("</svg>")
        return "\n".join(out) + "\n"


def render_svg(drawing: Drawing, lang: str = "en", style: Style | None = None) -> str:
    """Render one AGD sheet as an SVG document string (deterministic)."""
    return _Svg(normalize(drawing), lang, style or default_style()).render()
