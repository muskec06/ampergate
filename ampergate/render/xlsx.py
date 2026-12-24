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
from typing import Any, cast

from openpyxl import Workbook
from openpyxl.styles import Font

from ampergate.drawing.model import TextContent
from ampergate.i18n import t
from ampergate.layout.tables import TableData
from ampergate.render.svg import text_of
from ampergate.report.calcreport import CalcReport
from ampergate.report.write import finding_line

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


def _add_table(wb: Workbook, table: TableData, lang: str) -> None:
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


def _workbook() -> Workbook:
    wb = Workbook()
    for sheet in list(wb.worksheets):
        wb.remove(sheet)
    wb.properties.creator = "ampergate"
    wb.properties.created = FIXED_DATE
    wb.properties.modified = FIXED_DATE
    wb.properties.lastModifiedBy = "ampergate"
    return wb


def _save(wb: Workbook) -> bytes:
    buf = io.BytesIO()
    wb.save(buf)
    return _fixed_zip(buf.getvalue())


def render_report_xlsx(report: CalcReport, lang: str = "en") -> bytes:
    """Calculation report workbook: cover, findings, one sheet per table, sources."""
    wb = _workbook()
    ws = wb.create_sheet(t("report.sheet.cover", lang)[:31])
    ws.cell(row=1, column=1, value=t("report.title", lang, project=report.project)).font = Font(bold=True)
    ws.cell(row=2, column=1, value=t("summary.draft", lang))
    ws.cell(row=3, column=1, value=t("drawing.title.hash", lang, hash=report.spec_hash[:12]))
    for i, f in enumerate(report.cover, start=5):
        ws.cell(row=i, column=1, value=t(f"tb.{f.field}", lang))
        ws.cell(row=i, column=2, value=f.value if f.value is not None else t("tb.missing", lang))
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 50
    ws = wb.create_sheet(t("report.sheet.findings", lang)[:31])
    heads = [
        "report.col.severity",
        "report.col.rule",
        "report.col.element",
        "report.col.value",
        "report.col.limit",
        "report.col.unit",
        "report.col.source",
        "report.col.verified",
        "report.col.text",
    ]
    for j, key in enumerate(heads, start=1):
        ws.cell(row=1, column=j, value=t(key, lang)).font = Font(bold=True)
    for i, f in enumerate(report.checks.findings, start=2):
        values: list[object] = [
            t(f"severity.{f.severity}", lang),
            f.rule_id,
            f.element_id,
            f.value,
            f.limit,
            f.unit,
            f.source,
            t("report.verified" if f.verified else "report.unverified", lang),
            finding_line(f, lang),
        ]
        for j, v in enumerate(values, start=1):
            ws.cell(row=i, column=j, value=cast(Any, v))
    for table in report.tables:
        _add_table(wb, table, lang)
    ws = wb.create_sheet(t("report.sheet.sources", lang)[:31])
    for j, key in enumerate(("report.col.source", "report.col.verified", "report.col.used_for"), start=1):
        ws.cell(row=1, column=j, value=t(key, lang)).font = Font(bold=True)
    for i, src in enumerate(report.sources, start=2):
        ws.cell(row=i, column=1, value=src.source)
        ws.cell(row=i, column=2, value=t("report.verified" if src.verified else "report.unverified", lang))
        ws.cell(row=i, column=3, value=", ".join(src.used_for))
    ws.column_dimensions["A"].width = 70
    ws.column_dimensions["C"].width = 60
    return _save(wb)


def render_xlsx(tables: list[TableData], lang: str = "en") -> bytes:
    wb = _workbook()
    for table in tables:
        _add_table(wb, table, lang)
    return _save(wb)
