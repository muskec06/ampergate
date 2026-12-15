# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Tables -> XLSX with openpyxl: one sheet per table, i18n headers, numbers as numbers.

Deterministic: fixed document properties and zip entry dates.
"""

# openpyxl ships no type hints; strict unknown-type checks are relaxed for this boundary file only.
# pyright: reportUnknownMemberType=false, reportUnknownArgumentType=false, reportUnknownVariableType=false
# pyright: reportMissingTypeStubs=false

from __future__ import annotations

import io
import re
import zipfile
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Font

from ampergate.drawing.model import TextContent
from ampergate.layout.tables import TableData
from ampergate.render.svg import text_of

FIXED_DATE = datetime(2000, 1, 1)
NUMBER_FORMATS = {"int": "0", "1f": "0.0", "2f": "0.00"}


def _fixed_zip(data: bytes) -> bytes:
    """Rewrite the zip with fixed entry dates and order."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as src, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
        for name in src.namelist():
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            body = src.read(name)
            if name == "docProps/core.xml":
                # openpyxl stamps `modified` with the save time; pin it.
                body = re.sub(rb"(<dcterms:modified[^>]*>)[^<]*", rb"\g<1>2000-01-01T00:00:00Z", body)
            dst.writestr(info, body)
    return out.getvalue()


def render_xlsx(tables: list[TableData], lang: str = "en") -> bytes:
    wb = Workbook()
    for sheet in list(wb.worksheets):
        wb.remove(sheet)
    wb.properties.creator = "ampergate"
    wb.properties.created = FIXED_DATE
    wb.properties.modified = FIXED_DATE
    wb.properties.lastModifiedBy = "ampergate"
    for table in tables:
        ws = wb.create_sheet(text_of(TextContent(key=f"table.sheet.{table.name}"), lang)[:31])
        cols = table.definition.columns
        for j, c in enumerate(cols, start=1):
            cell = ws.cell(row=1, column=j, value=text_of(TextContent(key=c.header), lang))
            cell.font = Font(bold=True)
            ws.column_dimensions[cell.column_letter].width = max(10, round(c.width / 2))
        for i, row in enumerate(table.rows, start=2):
            for j, c in enumerate(cols, start=1):
                value = row.get(c.field)
                if isinstance(value, TextContent):
                    value = text_of(value, lang)
                cell = ws.cell(row=i, column=j, value=value)
                if isinstance(value, float) and c.format in NUMBER_FORMATS:
                    cell.number_format = NUMBER_FORMATS[c.format]
        r = len(table.rows) + 3
        for note in table.notes:
            ws.cell(row=r, column=1, value=text_of(note, lang))
            r += 1
    buf = io.BytesIO()
    wb.save(buf)
    return _fixed_zip(buf.getvalue())
