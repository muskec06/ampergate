# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""AGD -> PDF (phase 14 step 02, D-093, D-095). One AGD sheet per page, units mm.

The page content is scaled by 72/25.4 so drawing coordinates stay in mm; AGD is y-up like PDF, so
nothing is flipped. Strokes and text colours come from the renderer style, as for SVG. The font
(fonts/Roboto-*-subset.ttf, Apache-2.0, regular and bold) is embedded, so every viewer shows the same glyphs,
and has a ToUnicode map for search and copy. Text is placed by its real width: aligned in its
reserved box, baseline at style.text.baseline x height, squeezed with Tz when it is wider than the
box. A character the font lacks prints as '?'; `missing_glyphs` lists them so the CLI can say so.
Bytes are deterministic: no dates, no /ID, no compression.
"""

from __future__ import annotations

import io
import math
from collections.abc import Callable
from functools import cache
from importlib.resources import files
from typing import Any

from fontTools.ttLib import TTFont  # pyright: ignore[reportMissingTypeStubs]

from ampergate.drawing.io import normalize
from ampergate.drawing.lines import single_lines
from ampergate.drawing.model import (
    ROLE_ORDER,
    ArcShape,
    CircleShape,
    Drawing,
    Item,
    LineShape,
    PolylineShape,
    RectShape,
    Shape,
    SymbolRef,
    Table,
    Text,
    TextContent,
)
from ampergate.i18n import t
from ampergate.render.style import Style, default_style

PT_PER_MM = 72 / 25.4
_K = 0.5522847498  # cubic Bezier quarter-circle constant
_ANCHOR = {"l": 0.0, "c": 0.5, "r": 1.0}
_VALIGN = {"b": 0.0, "m": 0.5, "t": 1.0}


def n(v: float) -> str:
    text = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _rgb(hexcolor: str) -> str:
    r, g, b = (int(hexcolor[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return f"{n(r)} {n(g)} {n(b)}"


class _Font:
    """The embedded font: glyph ids, advance widths and descriptor values from the TTF tables."""

    def __init__(self, data: bytes) -> None:
        self.data = data
        tt: Any = TTFont(io.BytesIO(data))
        scale = 1000 / tt["head"].unitsPerEm
        order: list[str] = tt.getGlyphOrder()
        metrics = tt["hmtx"].metrics
        self.widths: list[int] = [round(metrics[g][0] * scale) for g in order]
        index = {name: i for i, name in enumerate(order)}
        self.gid: dict[str, int] = {chr(u): index[name] for u, name in tt.getBestCmap().items()}
        head, hhea = tt["head"], tt["hhea"]
        self.bbox = [round(v * scale) for v in (head.xMin, head.yMin, head.xMax, head.yMax)]
        self.ascent, self.descent = round(hhea.ascent * scale), round(hhea.descent * scale)

    def glyphs(self, text: str) -> list[int]:
        return [self.gid.get(ch, self.gid["?"]) for ch in text]

    def width(self, text: str, height: float) -> float:
        return sum(self.widths[g] for g in self.glyphs(text)) * height / 1000


@cache
def _font(weight: str = "Regular") -> _Font:
    return _Font(files("ampergate.render").joinpath("fonts", f"Roboto-{weight}-subset.ttf").read_bytes())


def text_of(content: TextContent, lang: str) -> str:
    if content.literal is not None:
        return content.literal
    assert content.key is not None
    return t(content.key, lang, **content.args)


def _arc_path(cx: float, cy: float, r: float, a0: float, a1: float) -> str:
    """Counter-clockwise arc from a0 to a1 degrees as Bezier segments of at most 90 degrees."""
    sweep = (a1 - a0) % 360 or 360
    parts = max(1, math.ceil(sweep / 90 - 1e-9))
    step = math.radians(sweep / parts)
    k = 4 / 3 * math.tan(step / 4)
    a = math.radians(a0)
    out = [f"{n(cx + r * math.cos(a))} {n(cy + r * math.sin(a))} m"]
    for _ in range(parts):
        b = a + step
        p1 = (cx + r * (math.cos(a) - k * math.sin(a)), cy + r * (math.sin(a) + k * math.cos(a)))
        p2 = (cx + r * (math.cos(b) + k * math.sin(b)), cy + r * (math.sin(b) - k * math.cos(b)))
        p3 = (cx + r * math.cos(b), cy + r * math.sin(b))
        out.append(f"{n(p1[0])} {n(p1[1])} {n(p2[0])} {n(p2[1])} {n(p3[0])} {n(p3[1])} c")
        a = b
    return " ".join(out)


class _Page:
    def __init__(self, drawing: Drawing, lang: str, style: Style) -> None:
        self.d = drawing
        self.lang = lang
        self.style = style
        self.bold = False
        self.paint = "S"

    def shape(self, s: Shape | Item) -> str:
        if isinstance(s, LineShape):
            return f"{n(s.x1)} {n(s.y1)} m {n(s.x2)} {n(s.y2)} l S"
        if isinstance(s, PolylineShape):
            (x0, y0), *rest = s.points
            path = f"{n(x0)} {n(y0)} m " + " ".join(f"{n(x)} {n(y)} l" for x, y in rest)
            return path + (f" h {self.paint}" if s.closed else " S")
        if isinstance(s, RectShape):
            return f"{n(s.x)} {n(s.y)} {n(s.w)} {n(s.h)} re {self.paint}"
        if isinstance(s, CircleShape):
            return _arc_path(s.cx, s.cy, s.r, 0, 360) + f" h {self.paint}"
        assert isinstance(s, ArcShape)
        return _arc_path(s.cx, s.cy, s.r, s.start_deg, s.end_deg) + " S"

    def text_box(self, x: float, y: float, w: float, h: float, align: str, value: str, rot: int) -> str:
        """Text in a box: x, y = box lower-left, w along the run, h text height."""
        font = _font("Bold" if self.bold else "Regular")
        real = font.width(value, h)
        run_w = min(real, w)
        scale = 100 * w / real if real > w + 1e-9 else 100.0
        frac = _ANCHOR[align]
        dx = frac * (w - run_w)
        base = self.style.text.baseline * h
        rotated = f"0 1 -1 0 {n(x + h - base)} {n(y + dx)} Tm"
        matrix = rotated if rot == 90 else f"1 0 0 1 {n(x + dx)} {n(y + base)} Tm"
        codes = "".join(f"{g:04X}" for g in font.glyphs(value))
        return f"BT {matrix} {n(scale)} Tz /{'F2' if self.bold else 'F1'} {n(h)} Tf <{codes}> Tj ET"

    def item(self, item: Item) -> str:
        if isinstance(item, SymbolRef):
            sym = self.d.symbols[item.name]
            a = math.radians(item.rotation)
            c, s = math.cos(a), math.sin(a)
            body = " ".join(self.shape(x) for x in sym.shapes)
            return f"q {n(c)} {n(s)} {n(-s)} {n(c)} {n(item.x)} {n(item.y)} cm {body} Q"
        if isinstance(item, Text) and item.lines > 1:
            return " ".join(self.item(one) for one in single_lines(item, text_of(item.content, self.lang)))
        if isinstance(item, Text):
            value = text_of(item.content, self.lang)
            w, h = (item.box_w, item.height) if item.rotation == 0 else (item.height, item.box_w)
            x0 = item.x - _ANCHOR[item.anchor[1]] * w
            y0 = item.y - _VALIGN[item.anchor[0]] * h
            if item.rotation == 90:
                return self.text_box(x0, y0, item.box_w, item.height, item.anchor[1], value, 90)
            return self.text_box(x0, y0, w, h, item.anchor[1], value, 0)
        if isinstance(item, Table):
            return self.table(item)
        return self.shape(item)

    def table(self, tb: Table) -> str:
        pad = self.style.text.cell_padding
        rows = [[c.header for c in tb.columns], *tb.rows]
        width = sum(c.width for c in tb.columns)
        bottom = tb.y - tb.row_height * len(rows)
        head = f"{n(tb.x)} {n(tb.y - tb.row_height)} {n(width)} {n(tb.row_height)} re f"
        parts = [
            f"q {_rgb(self.style.text.table_header_fill)} rg {head} Q",
            *(
                f"q {_rgb(self.style.text.table_strong_fill)} rg {n(tb.x)} {n(tb.y - (r + 2) * tb.row_height)} "
                f"{n(width)} {n(tb.row_height)} re f Q"
                for r in tb.strong
            ),
            f"{n(tb.x)} {n(bottom)} {n(width)} {n(tb.y - bottom)} re S",
        ]
        for r in range(1, len(rows)):
            yy = tb.y - r * tb.row_height
            parts.append(f"{n(tb.x)} {n(yy)} m {n(tb.x + width)} {n(yy)} l S")
        x = tb.x
        for c in tb.columns[:-1]:
            x += c.width
            parts.append(f"{n(x)} {n(tb.y)} m {n(x)} {n(bottom)} l S")
        texts: list[str] = []
        for r, row in enumerate(rows):
            y0 = tb.y - (r + 1) * tb.row_height + (tb.row_height - tb.text_height) / 2
            x = tb.x
            self.bold = r == 0 or r - 1 in tb.strong
            for c, cell in zip(tb.columns, row, strict=True):
                w = max(c.width - 2 * pad, 0.01)
                texts.append(self.text_box(x + pad, y0, w, tb.text_height, c.align, text_of(cell, self.lang), 0))
                x += c.width
        self.bold = False
        return " ".join(parts) + f" q {_rgb(self.style.text.fill)} rg " + " ".join(texts) + " Q"

    def content(self) -> str:
        st = self.style
        w, h = self.d.sheet.width, self.d.sheet.height
        out = [f"{n(PT_PER_MM)} 0 0 {n(PT_PER_MM)} 0 0 cm 1 J 1 j"]
        out.append(f"{_rgb(st.background)} rg 0 0 {n(w)} {n(h)} re f")
        for role in ROLE_ORDER:
            items = [i for i in self.d.items if i.role == role]
            if not items:
                continue
            rs = st.roles[role]
            self.bold = rs.bold
            self.paint = "f" if rs.fill is not None else "S"
            fill = rs.fill or rs.text or st.text.fill
            dash = f" [{' '.join(n(v) for v in rs.dash)}] 0 d 0 J" if rs.dash else ""
            out.append(f"q {_rgb(rs.stroke)} RG {_rgb(fill)} rg {n(rs.width)} w{dash}")
            out.extend(self.item(i) for i in items)
            out.append("Q")
        return "\n".join(out) + "\n"


def missing_glyphs(pages: list[Drawing], lang: str) -> list[str]:
    """Characters in the drawings' texts that the embedded font lacks (they print as '?')."""
    known = _font().gid
    seen: set[str] = set()
    for d in pages:
        for it in d.items:
            if isinstance(it, Text):
                seen |= set(text_of(it.content, lang))
            elif isinstance(it, Table):
                for cell in [*(c.header for c in it.columns), *(c for row in it.rows for c in row)]:
                    seen |= set(text_of(cell, lang))
    return sorted(ch for ch in seen if ch not in known)


def _to_unicode(font: _Font) -> bytes:
    """CMap glyph id -> character; the lowest code point wins when two share a glyph."""
    back: dict[int, str] = {}
    for ch, g in sorted(font.gid.items()):
        back.setdefault(g, ch)
    pairs = [f"<{g:04X}> <{ord(ch):04X}>" for g, ch in sorted(back.items())]
    blocks = [pairs[i : i + 100] for i in range(0, len(pairs), 100)]
    body = "\n".join(f"{len(b)} beginbfchar\n" + "\n".join(b) + "\nendbfchar" for b in blocks)
    return (
        "/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
        "/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n"
        f"1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n{body}\n"
        "endcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n"
    ).encode("ascii")


def _add_font(add: Callable[[bytes], int], weight: str) -> int:
    """Font objects (TrueType as a CID font with Identity-H); returns the Type0 font's object id."""
    font = _font(weight)
    name = f"AMPGAT+Roboto-{weight}"
    file = add(
        f"<< /Length {len(font.data)} /Length1 {len(font.data)} >>\nstream\n".encode() + font.data + b"\nendstream"
    )
    bbox = " ".join(map(str, font.bbox))
    stem = 140 if weight == "Bold" else 80
    descriptor = add(
        (
            f"<< /Type /FontDescriptor /FontName /{name} /Flags 32 /FontBBox [{bbox}] /ItalicAngle 0 "
            f"/Ascent {font.ascent} /Descent {font.descent} /CapHeight 711 /StemV {stem} /FontFile2 {file} 0 R >>"
        ).encode()
    )
    widths = " ".join(map(str, font.widths))
    cid = add(
        (
            f"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /{name} /CIDToGIDMap /Identity "
            "/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> "
            f"/FontDescriptor {descriptor} 0 R /DW 0 /W [0 [{widths}]] >>"
        ).encode()
    )
    cmap = _to_unicode(font)
    uni = add(f"<< /Length {len(cmap)} >>\nstream\n".encode() + cmap + b"endstream")
    return add(
        (
            f"<< /Type /Font /Subtype /Type0 /BaseFont /{name} /Encoding /Identity-H "
            f"/DescendantFonts [{cid} 0 R] /ToUnicode {uni} 0 R >>"
        ).encode()
    )


def render_pdf_pages(
    pages: list[Drawing], lang: str = "en", outline: list[str] | None = None, style: Style | None = None
) -> bytes:
    """Render AGD sheets as one PDF, one page each (own size); optional outline titles per page."""
    st = style or default_style()
    objs: list[bytes] = []

    def add(body: bytes) -> int:
        objs.append(body)
        return len(objs)

    def pdfstr(text: str) -> str:
        data = ("\ufeff" + text).encode("utf-16-be")
        return "<" + data.hex().upper() + ">"

    catalog = add(b"")
    pages_id = add(b"")
    f1 = _add_font(add, "Regular")
    f2 = _add_font(add, "Bold")
    page_ids: list[int] = []
    for d in pages:
        dn = normalize(d)
        data = _Page(dn, lang, st).content().encode("latin-1")
        stream = add(f"<< /Length {len(data)} >>\nstream\n".encode("ascii") + data + b"endstream")
        w, h = dn.sheet.width * PT_PER_MM, dn.sheet.height * PT_PER_MM
        page_ids.append(
            add(
                (
                    f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {n(w)} {n(h)}] "
                    f"/Resources << /Font << /F1 {f1} 0 R /F2 {f2} 0 R >> >> /Contents {stream} 0 R >>"
                ).encode("ascii")
            )
        )
    kids = " ".join(f"{p} 0 R" for p in page_ids)
    objs[pages_id - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")
    extra = ""
    if outline:
        root = add(b"")
        first = len(objs) + 1
        ids = list(range(first, first + len(outline)))
        for i, (title, pid) in enumerate(zip(outline, page_ids, strict=True)):
            links = f"/Parent {root} 0 R"
            if i > 0:
                links += f" /Prev {ids[i - 1]} 0 R"
            if i < len(ids) - 1:
                links += f" /Next {ids[i + 1]} 0 R"
            add(f"<< /Title {pdfstr(title)} {links} /Dest [{pid} 0 R /Fit] >>".encode("ascii"))
        objs[root - 1] = f"<< /Type /Outlines /First {ids[0]} 0 R /Last {ids[-1]} 0 R /Count {len(ids)} >>".encode(
            "ascii"
        )
        extra = f" /Outlines {root} 0 R /PageMode /UseOutlines"
    objs[catalog - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R{extra} >>".encode("ascii")
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = []
    for i, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode("ascii") + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii")
    out += b"".join(f"{o:010d} 00000 n \n".encode("ascii") for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root {catalog} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii")
    return bytes(out)


def render_pdf(drawing: Drawing, lang: str = "en", style: Style | None = None) -> bytes:
    """Render one AGD sheet as a one-page PDF (deterministic bytes)."""
    return render_pdf_pages([drawing], lang, style=style)
