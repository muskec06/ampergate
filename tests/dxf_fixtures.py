# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# ezdxf ships incomplete type hints; strict unknown-type checks are relaxed for this test helper.
# pyright: reportUnknownMemberType=false, reportUnknownArgumentType=false, reportPrivateImportUsage=false
"""Synthetic third-party-style riser DXF for import tests (written here, not copied from a drawing).

Two panels (ANA at x=10, DAIRE at x=230) and four circuit columns: three near ANA, one near DAIRE.
"""

from __future__ import annotations

import io

import ezdxf

COLUMNS: list[tuple[float, list[str]]] = [
    (40, ["W-OTOMAT C16", "NYM 3x2,5 mm2", "L=25 m", "P=1,2 kW", "%e=1.8"]),
    (80, ["C25", "NYM 5x4 mm2", "L=30 m", "P=7,5 kW"]),
    (120, ["C10", "NYM 3x1,5"]),
    (230, ["B16", "NYM 3x2,5", "L=12 m", "P=2000 W"]),
]


def riser_dxf() -> str:
    doc = ezdxf.new("R2010")
    blk = doc.blocks.new("PANO")
    blk.add_lwpolyline([(0, 0), (20, 0), (20, 10), (0, 10)], close=True)
    blk.add_attdef("NAME", (0, 0))
    doc.blocks.new("LOGO").add_circle((0, 0), 3)
    msp = doc.modelspace()
    for x, name in ((10.0, "ANA"), (230.0, "DAIRE")):
        msp.add_blockref("PANO", (x, 100), dxfattribs={"layer": "PANO"}).add_attrib("NAME", name, (x, 100))
    for x, texts in COLUMNS:
        for i, text in enumerate(texts):
            msp.add_text(text, dxfattribs={"layer": "YAZI", "insert": (x, 80 - 6 * i)})
    msp.add_text("Kolon şeması", dxfattribs={"layer": "BASLIK", "insert": (10, 150)})
    msp.add_blockref("LOGO", (300, 150))
    stream = io.StringIO()
    doc.write(stream)
    return stream.getvalue()
