# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# ezdxf ships incomplete type hints; strict unknown-type checks are relaxed for this boundary file only.
# pyright: reportUnknownMemberType=false, reportUnknownArgumentType=false, reportUnknownVariableType=false
# pyright: reportPrivateImportUsage=false
"""AGD -> DXF (R2010, mm) with ezdxf.

Roles map to layers (style.yaml `dxf.layers`); symbols become blocks `AG-<NAME>` inserted
with rotation; text is a TEXT entity placed like the SVG renderer (baseline at
`style.text.baseline` x height above the box bottom) and squeezed with a width factor when
the own width estimate exceeds the reserved box. The source spec (canonical JSON) and its
hash are stored in an XRECORD `AMPERGATE_SPEC` in the root dictionary so ampergate's own DXF
files can be read back. Dates, GUIDs and ezdxf metadata are fixed (ezdxf option
`write_fixed_meta_data_for_testing`), so output is deterministic. Every entity drawn for an
item carries XDATA `AMPERGATE` with the item's ref (element id), so the importer can map
entities back to spec elements (D-061).
"""

from __future__ import annotations

import io
from typing import Any, cast

import ezdxf
from ezdxf.document import Drawing as DxfDocument
from ezdxf.enums import TextEntityAlignment
from ezdxf.layouts import BlockLayout, Modelspace
from ezdxf.sections.classes import REQ_R2004, REQUIRED_CLASSES

from ampergate.drawing.io import normalize
from ampergate.drawing.lines import single_lines
from ampergate.drawing.model import (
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
)
from ampergate.drawing.textwidth import text_width
from ampergate.render.style import Style, default_style
from ampergate.render.svg import text_of

PAYLOAD_KEY = "AMPERGATE_SPEC"
APPID = "AMPERGATE"
CHUNK = 250
_ALIGN = {
    "l": (TextEntityAlignment.LEFT, 0.0),
    "c": (TextEntityAlignment.CENTER, 0.5),
    "r": (TextEntityAlignment.RIGHT, 1.0),
}
_VALIGN = {"b": 0.0, "m": 0.5, "t": 1.0}

Layout = Modelspace | BlockLayout


def _shape(space: Layout, s: Shape | Item, attribs: dict[str, Any]) -> Any:
    if isinstance(s, LineShape):
        return space.add_line((s.x1, s.y1), (s.x2, s.y2), dxfattribs=attribs)
    if isinstance(s, PolylineShape):
        return space.add_lwpolyline(list(s.points), close=s.closed, dxfattribs=attribs)
    if isinstance(s, RectShape):
        pts = [(s.x, s.y), (s.x + s.w, s.y), (s.x + s.w, s.y + s.h), (s.x, s.y + s.h)]
        return space.add_lwpolyline(pts, close=True, dxfattribs=attribs)
    if isinstance(s, CircleShape):
        return space.add_circle((s.cx, s.cy), s.r, dxfattribs=attribs)
    assert isinstance(s, ArcShape)
    return space.add_arc((s.cx, s.cy), s.r, s.start_deg, s.end_deg, dxfattribs=attribs)


class _Dxf:
    def __init__(self, drawing: Drawing, lang: str, style: Style) -> None:
        self.d = drawing
        self.lang = lang
        self.style = style
        self.doc: DxfDocument = ezdxf.new("R2010", setup=False, units=4)
        self.msp = self.doc.modelspace()

    def text(
        self,
        layer: str,
        x0: float,
        y0: float,
        w: float,
        h: float,
        align: str,
        value: str,
        rot: int,
        ref: str,
        bold: bool = False,
    ) -> None:
        """Text in a box with lower-left (x0, y0) in the unrotated frame of the text."""
        enum, frac = _ALIGN[align]
        need = text_width(value, h)
        factor = min(1.0, w / need) if need > 0 else 1.0
        base = self.style.text.baseline * h
        pos = (x0 + h - base, y0 + frac * w) if rot == 90 else (x0 + frac * w, y0 + base)
        style = "AG-BOLD" if bold or layer == self.style.dxf.layers["heading"].name else "AG-TEXT"
        attribs = {"layer": layer, "height": h, "style": style, "rotation": rot, "width": round(factor, 4)}
        entity = self.msp.add_text(value, dxfattribs=attribs)
        entity.set_placement(pos, align=enum)
        entity.set_xdata(APPID, [(1000, ref)])

    def _solid(self, item: Item, layer: str) -> None:
        """Solid hatch over a filled role's shape; the outline is drawn as well, so it can be picked."""
        hatch = self.msp.add_hatch(color=256, dxfattribs={"layer": layer})
        if isinstance(item, RectShape):
            hatch.paths.add_polyline_path(
                [
                    (item.x, item.y),
                    (item.x + item.w, item.y),
                    (item.x + item.w, item.y + item.h),
                    (item.x, item.y + item.h),
                ]
            )
        elif isinstance(item, CircleShape):
            hatch.paths.add_edge_path().add_arc((item.cx, item.cy), item.r, 0, 360)
        hatch.set_xdata(APPID, [(1000, item.ref)])

    def item(self, item: Item) -> None:
        layer = self.style.dxf.layers[item.role].name
        if isinstance(item, SymbolRef):
            ref = self.msp.add_blockref(
                f"AG-{item.name.upper()}", (item.x, item.y), dxfattribs={"layer": layer, "rotation": item.rotation}
            )
            ref.set_xdata(APPID, [(1000, item.ref)])
        elif isinstance(item, Text) and item.lines > 1:
            for one in single_lines(item, text_of(item.content, self.lang)):
                self.item(one)
        elif isinstance(item, Text):
            w, h = (item.box_w, item.height) if item.rotation == 0 else (item.height, item.box_w)
            x0 = item.x - _ALIGN[item.anchor[1]][1] * w
            y0 = item.y - _VALIGN[item.anchor[0]] * h
            self.text(
                layer,
                x0,
                y0,
                item.box_w,
                item.height,
                item.anchor[1],
                text_of(item.content, self.lang),
                item.rotation,
                item.ref,
            )
        elif isinstance(item, Table):
            self.table(item, layer)
        else:
            if self.style.roles[item.role].fill is not None and isinstance(item, RectShape | CircleShape):
                self._solid(item, layer)
            _shape(self.msp, item, {"layer": layer}).set_xdata(APPID, [(1000, item.ref)])

    def table(self, tb: Table, layer: str) -> None:
        pad = self.style.text.cell_padding
        rows = [[c.header for c in tb.columns], *tb.rows]
        width = sum(c.width for c in tb.columns)
        bottom = tb.y - tb.row_height * len(rows)
        a = {"layer": layer}
        self.msp.add_lwpolyline(
            [(tb.x, bottom), (tb.x + width, bottom), (tb.x + width, tb.y), (tb.x, tb.y)], close=True, dxfattribs=a
        )
        for r in range(1, len(rows)):
            y = tb.y - r * tb.row_height
            self.msp.add_line((tb.x, y), (tb.x + width, y), dxfattribs=a)
        x = tb.x
        for c in tb.columns[:-1]:
            x += c.width
            self.msp.add_line((x, tb.y), (x, bottom), dxfattribs=a)
        for r, row in enumerate(rows):
            y0 = tb.y - (r + 1) * tb.row_height + (tb.row_height - tb.text_height) / 2
            x = tb.x
            for c, cell in zip(tb.columns, row, strict=True):
                self.text(
                    layer,
                    x + pad,
                    y0,
                    max(c.width - 2 * pad, 0.01),
                    tb.text_height,
                    c.align,
                    text_of(cell, self.lang),
                    0,
                    tb.ref,
                    r == 0 or r - 1 in tb.strong,
                )
                x += c.width

    def render(self, spec_json: str | None) -> str:
        doc = self.doc
        doc.header["$EXTMIN"] = (0, 0, 0)
        doc.header["$EXTMAX"] = (self.d.sheet.width, self.d.sheet.height, 0)
        doc.styles.add("AG-TEXT", font=self.style.dxf.text_font)
        doc.styles.add("AG-BOLD", font=self.style.dxf.bold_font)
        dash = self.style.roles["grid"].dash
        if dash:
            # DXF pattern: total length, then dash (+) and gap (-) lengths.
            doc.linetypes.add("AG-DASH", [sum(dash), *(v if i % 2 == 0 else -v for i, v in enumerate(dash))])
        doc.appids.add(APPID)
        for layer in self.style.dxf.layers.values():
            linetype = "AG-DASH" if layer.dashed and dash else "Continuous"
            doc.layers.add(layer.name, color=layer.color, lineweight=layer.lineweight, linetype=linetype)
        for name, sym in sorted(self.d.symbols.items()):
            block = doc.blocks.new(f"AG-{name.upper()}")
            for s in sym.shapes:
                _shape(block, s, {"layer": "0", "color": 0})
        for item in self.d.items:
            self.item(item)
        tags: list[tuple[int, str]] = [(1, self.d.spec_hash or "")]
        if spec_json is not None:
            tags += [(1, spec_json[i : i + CHUNK]) for i in range(0, len(spec_json), CHUNK)]
        xrec = doc.objects.add_xrecord(owner=doc.rootdict.dxf.handle)
        xrec.reset(tags)
        doc.rootdict[PAYLOAD_KEY] = xrec
        # ezdxf adds CLASS entries for used types from a set (hash-seed dependent order);
        # adding them first in a fixed order keeps the CLASSES section identical across runs.
        for name in REQUIRED_CLASSES.get(doc.dxfversion, REQ_R2004):
            doc.classes.add_class(name)
        for name in sorted(doc.entitydb.dxf_types_in_use()):
            doc.classes.add_class(name)
        stream = io.StringIO()
        doc.write(stream)
        return stream.getvalue()


def render_dxf(drawing: Drawing, lang: str = "en", style: Style | None = None, spec_json: str | None = None) -> str:
    """Render one AGD sheet as DXF text; `spec_json` (canonical spec) is embedded when given."""
    # Fixed dates, GUIDs and ezdxf markers (set at creation and at write) for identical output.
    fixed = ezdxf.options.write_fixed_meta_data_for_testing
    ezdxf.options.write_fixed_meta_data_for_testing = True
    try:
        return _Dxf(normalize(drawing), lang, style or default_style()).render(spec_json)
    finally:
        ezdxf.options.write_fixed_meta_data_for_testing = fixed


def read_payload(doc: DxfDocument) -> tuple[str, str | None]:
    """(spec hash, spec JSON or None) embedded by `render_dxf`."""
    xrec = cast(Any, doc.rootdict.get(PAYLOAD_KEY))
    if xrec is None:
        raise KeyError(PAYLOAD_KEY)
    values = [str(v) for _, v in xrec.tags]
    return values[0], ("".join(values[1:]) or None)


__all__ = ["APPID", "PAYLOAD_KEY", "read_payload", "render_dxf"]
