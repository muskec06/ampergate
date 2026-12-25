# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# ezdxf ships incomplete type hints; strict unknown-type checks are relaxed for this boundary file only.
# pyright: reportUnknownMemberType=false, reportUnknownArgumentType=false, reportUnknownVariableType=false
# pyright: reportPrivateImportUsage=false
"""DXF -> imported sheet (phase 7 step 01, D-061).

Reads texts, block inserts and other entities of the model space with their layer, position and
the element id stored by ampergate's own DXF renderer (XDATA `AMPERGATE`; None in other files).
Layers are mapped back to AGD roles through the render style. The import target is a flat
`ImportedSheet`, not an AGD: DXF does not keep reserved text boxes or anchors.
"""

from __future__ import annotations

import io
from collections import Counter
from pathlib import Path
from typing import Any, cast

import ezdxf
from ezdxf.document import Drawing as DxfDocument
from pydantic import BaseModel, ConfigDict

from ampergate.drawing.lines import single_lines
from ampergate.drawing.model import Drawing, SymbolRef, Table, Text
from ampergate.render.dxf import APPID, read_payload
from ampergate.render.style import Style, default_style
from ampergate.render.svg import text_of


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ImportedText(_M):
    ref: str | None
    layer: str
    role: str | None
    text: str
    x: float
    y: float
    height: float
    rotation: float


class ImportedInsert(_M):
    ref: str | None
    layer: str
    role: str | None
    block: str
    x: float
    y: float
    rotation: float
    attribs: dict[str, str] = {}


class ImportedSheet(_M):
    texts: list[ImportedText]
    inserts: list[ImportedInsert]
    other: dict[str, int]
    """Count of the remaining entities by DXF type."""
    spec_hash: str | None
    spec_json: str | None


def _ref(entity: Any) -> str | None:
    if not entity.has_xdata(APPID):
        return None
    tags = [v for code, v in entity.get_xdata(APPID) if code == 1000]
    return str(tags[0]) if tags else None


def read_doc(doc: DxfDocument, style: Style | None = None) -> ImportedSheet:
    roles = {layer.name: role for role, layer in (style or default_style()).dxf.layers.items()}
    texts: list[ImportedText] = []
    inserts: list[ImportedInsert] = []
    other: Counter[str] = Counter()
    for e in doc.modelspace():
        kind = e.dxftype()
        layer = str(e.dxf.layer)
        if kind == "TEXT":
            pos = e.dxf.align_point if e.dxf.hasattr("align_point") else e.dxf.insert
            texts.append(
                ImportedText(
                    ref=_ref(e),
                    layer=layer,
                    role=roles.get(layer),
                    text=str(e.dxf.text),
                    x=round(float(pos[0]), 3),
                    y=round(float(pos[1]), 3),
                    height=float(e.dxf.height),
                    rotation=float(e.dxf.rotation),
                )
            )
        elif kind == "INSERT":
            inserts.append(
                ImportedInsert(
                    ref=_ref(e),
                    layer=layer,
                    role=roles.get(layer),
                    block=str(e.dxf.name),
                    x=round(float(e.dxf.insert[0]), 3),
                    y=round(float(e.dxf.insert[1]), 3),
                    rotation=float(e.dxf.rotation),
                    attribs={str(a.dxf.tag): str(a.dxf.text) for a in cast(Any, e).attribs},
                )
            )
        else:
            other[kind] += 1
    try:
        spec_hash, spec_json = read_payload(doc)
    except KeyError:
        spec_hash, spec_json = None, None
    return ImportedSheet(
        texts=texts,
        inserts=inserts,
        other=dict(sorted(other.items())),
        spec_hash=spec_hash or None,
        spec_json=spec_json,
    )


def read_dxf(source: Path | str, style: Style | None = None) -> ImportedSheet:
    """Read a DXF file (path) or DXF text (str)."""
    doc = ezdxf.readfile(source) if isinstance(source, Path) else ezdxf.read(io.StringIO(source))
    return read_doc(doc, style)


def expected_content(drawing: Drawing, lang: str) -> tuple[Counter[tuple[str, str]], Counter[tuple[str, str]]]:
    """(ref, text) and (ref, block) multisets an ampergate DXF of this drawing holds."""
    texts: Counter[tuple[str, str]] = Counter()
    blocks: Counter[tuple[str, str]] = Counter()
    for item in drawing.items:
        if isinstance(item, Text):
            for one in single_lines(item, text_of(item.content, lang)):
                texts[(item.ref, text_of(one.content, lang))] += 1
        elif isinstance(item, Table):
            for cell in [c.header for c in item.columns] + [c for row in item.rows for c in row]:
                texts[(item.ref, text_of(cell, lang))] += 1
        elif isinstance(item, SymbolRef):
            blocks[(item.ref, f"AG-{item.name.upper()}")] += 1
    return texts, blocks


def round_trip_diff(drawing: Drawing, sheet: ImportedSheet, lang: str) -> list[str]:
    """Differences between a drawing and its imported DXF, as lines; empty when they agree."""
    want_t, want_b = expected_content(drawing, lang)
    got_t: Counter[tuple[str, str]] = Counter((t.ref or "", t.text) for t in sheet.texts)
    got_b: Counter[tuple[str, str]] = Counter((i.ref or "", i.block) for i in sheet.inserts)
    out = [f"missing text {k}" for k in sorted((want_t - got_t).elements())]
    out += [f"extra text {k}" for k in sorted((got_t - want_t).elements())]
    out += [f"missing block {k}" for k in sorted((want_b - got_b).elements())]
    out += [f"extra block {k}" for k in sorted((got_b - want_b).elements())]
    return out
