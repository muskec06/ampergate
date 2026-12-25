# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""AGD -> PDF (stdlib only; phase 14 step 02, D-093). One AGD sheet per page, units mm.

The page content is scaled by 72/25.4 so drawing coordinates stay in mm; AGD is y-up like PDF, so
nothing is flipped. Strokes and text colours come from the renderer style, as for SVG. Text uses the
two base-14 fonts, not embedded: Helvetica with WinAnsi plus a Differences array for the Turkish
letters (Gbreve gbreve Idotaccent dotlessi Scedilla scedilla), and Symbol for the Greek letters and
the radical sign. Placement follows the SVG rules: box from anchor, baseline at style.text.baseline
x height, and when the width estimate exceeds the reserved box the run is squeezed with Tz.
Characters outside both fonts print as '?'. Bytes are deterministic: no dates, no /ID.
"""

from __future__ import annotations

import math

from ampergate.drawing.io import normalize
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
from ampergate.drawing.textwidth import text_width
from ampergate.i18n import t
from ampergate.render.style import Style, default_style

PT_PER_MM = 72 / 25.4
_K = 0.5522847498  # cubic Bezier quarter-circle constant
_ANCHOR = {"l": 0.0, "c": 0.5, "r": 1.0}
_VALIGN = {"b": 0.0, "m": 0.5, "t": 1.0}
# Helvetica: WinAnsi covers ASCII, Latin-1 (c, o, u with cedilla or diaeresis, superscript two,
# middle dot) and the em dash; six Turkish letters are mapped onto unused WinAnsi codes through
# /Differences.
_TR = {
    "\u011e": (0x81, "Gbreve"),
    "\u011f": (0x8D, "gbreve"),
    "\u0130": (0x8F, "Idotaccent"),
    "\u0131": (0x90, "dotlessi"),
    "\u015e": (0x9D, "Scedilla"),
    "\u015f": (0x9E, "scedilla"),
}
_WIN = {"\u2014": 0x97, "\u2013": 0x96, "\u2022": 0x95, "\u20ac": 0x80, "\u2026": 0x85}
# Symbol font codes (its built-in encoding).
_SYM = {
    "\u0394": 0x44,  # Delta
    "\u03a3": 0x53,  # Sigma
    "\u03a6": 0x46,  # Phi
    "\u03a9": 0x57,  # Omega
    "\u03c1": 0x72,  # rho
    "\u03c6": 0x6A,  # phi
    "\u221a": 0xD6,  # radical
    "\u2264": 0xA3,  # less or equal
    "\u2265": 0xB3,  # greater or equal
}


def n(v: float) -> str:
    text = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _rgb(hexcolor: str) -> str:
    r, g, b = (int(hexcolor[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return f"{n(r)} {n(g)} {n(b)}"


def _byte(ch: str) -> tuple[str, int]:
    """(font, code) for one character."""
    if ch in _TR:
        return "F1", _TR[ch][0]
    if ch in _WIN:
        return "F1", _WIN[ch]
    if ch in _SYM:
        return "F2", _SYM[ch]
    o = ord(ch)
    if 32 <= o <= 126 or 0xA0 <= o <= 0xFF:
        return "F1", o
    return "F1", ord("?")


def _escape(codes: list[int]) -> str:
    out: list[str] = []
    for c in codes:
        if c in (0x28, 0x29, 0x5C):
            out.append("\\" + chr(c))
        elif 32 <= c <= 126:
            out.append(chr(c))
        else:
            out.append(f"\\{c:03o}")
    return "(" + "".join(out) + ")"


def _runs(value: str) -> list[tuple[str, str]]:
    """Text split into (font, PDF string) runs."""
    runs: list[tuple[str, list[int]]] = []
    for ch in value:
        font, code = _byte(ch)
        if runs and runs[-1][0] == font:
            runs[-1][1].append(code)
        else:
            runs.append((font, [code]))
    return [(f, _escape(c)) for f, c in runs]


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

    def shape(self, s: Shape | Item) -> str:
        if isinstance(s, LineShape):
            return f"{n(s.x1)} {n(s.y1)} m {n(s.x2)} {n(s.y2)} l S"
        if isinstance(s, PolylineShape):
            (x0, y0), *rest = s.points
            path = f"{n(x0)} {n(y0)} m " + " ".join(f"{n(x)} {n(y)} l" for x, y in rest)
            return path + (" h S" if s.closed else " S")
        if isinstance(s, RectShape):
            return f"{n(s.x)} {n(s.y)} {n(s.w)} {n(s.h)} re S"
        if isinstance(s, CircleShape):
            return _arc_path(s.cx, s.cy, s.r, 0, 360) + " h S"
        assert isinstance(s, ArcShape)
        return _arc_path(s.cx, s.cy, s.r, s.start_deg, s.end_deg) + " S"

    def text_box(self, x: float, y: float, w: float, h: float, align: str, value: str, rot: int) -> str:
        """Text in a box: x, y = box lower-left, w along the run, h text height."""
        est = text_width(value, h)
        scale = 100.0
        run_w = est
        if est > w + 1e-9:
            scale = 100 * w / est
            run_w = w
        frac = _ANCHOR[align]
        dx = frac * (w - run_w)
        base = self.style.text.baseline * h
        rotated = f"0 1 -1 0 {n(x + h - base)} {n(y + dx)} Tm"
        matrix = rotated if rot == 90 else f"1 0 0 1 {n(x + dx)} {n(y + base)} Tm"
        body = " ".join(f"/{f} {n(h)} Tf {s} Tj" for f, s in _runs(value))
        return f"BT {matrix} {n(scale)} Tz {body} ET"

    def item(self, item: Item) -> str:
        if isinstance(item, SymbolRef):
            sym = self.d.symbols[item.name]
            a = math.radians(item.rotation)
            c, s = math.cos(a), math.sin(a)
            body = " ".join(self.shape(x) for x in sym.shapes)
            return f"q {n(c)} {n(s)} {n(-s)} {n(c)} {n(item.x)} {n(item.y)} cm {body} Q"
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
        parts = [f"{n(tb.x)} {n(bottom)} {n(width)} {n(tb.y - bottom)} re S"]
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
            for c, cell in zip(tb.columns, row, strict=True):
                w = max(c.width - 2 * pad, 0.01)
                texts.append(self.text_box(x + pad, y0, w, tb.text_height, "l", text_of(cell, self.lang), 0))
                x += c.width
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
            out.append(f"q {_rgb(rs.stroke)} RG {_rgb(st.text.fill)} rg {n(rs.width)} w")
            out.extend(self.item(i) for i in items)
            out.append("Q")
        return "\n".join(out) + "\n"


def _font_objects() -> tuple[str, str]:
    diffs = " ".join(f"{code} /{name}" for code, name in sorted(_TR.values()))
    helv = (
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        f"/Encoding << /Type /Encoding /BaseEncoding /WinAnsiEncoding /Differences [{diffs}] >> >>"
    )
    sym = "<< /Type /Font /Subtype /Type1 /BaseFont /Symbol >>"
    return helv, sym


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
    helv, sym = _font_objects()
    f1 = add(helv.encode("ascii"))
    f2 = add(sym.encode("ascii"))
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
