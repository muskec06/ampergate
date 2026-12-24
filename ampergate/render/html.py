# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Calculation report as one self-contained HTML page (standard library only, D-051)."""

from __future__ import annotations

from html import escape

from ampergate.drawing.model import TextContent
from ampergate.i18n import t
from ampergate.layout.tables import TableData, format_cell
from ampergate.render.svg import text_of
from ampergate.report.calcreport import CalcReport
from ampergate.report.write import finding_line

STYLE = (
    "body{font-family:sans-serif;font-size:13px;margin:24px;color:#000}"
    "table{border-collapse:collapse;margin:8px 0 4px}"
    "td,th{border:1px solid #444;padding:2px 6px;text-align:left;vertical-align:top}"
    "th{background:#eee}.note{margin:2px 0;color:#333}.unverified{color:#a00}"
)


def _row(cells: list[str], tag: str = "td") -> str:
    return "<tr>" + "".join(f"<{tag}>{escape(c)}</{tag}>" for c in cells) + "</tr>"


def _table(table: TableData, lang: str) -> str:
    cols = table.definition.columns
    title = text_of(TextContent(key=f"table.sheet.{table.name}"), lang)
    head = _row([text_of(TextContent(key=c.header), lang) for c in cols], "th")
    body = "".join(_row([text_of(format_cell(r.get(c.field), c.format), lang) for c in cols]) for r in table.rows)
    notes = "".join(f'<p class="note">{escape(text_of(n, lang))}</p>' for n in table.notes)
    return f"<h2>{escape(title)}</h2><table>{head}{body}</table>{notes}"


def render_report_html(report: CalcReport, lang: str = "en") -> str:
    def tx(key: str, **args: object) -> str:
        return escape(t(key, lang, **args))

    parts = [
        "<!DOCTYPE html>",
        f'<html lang="{lang}"><head><meta charset="utf-8">',
        f"<title>{tx('report.title', project=report.project)}</title>",
        f"<style>{STYLE}</style></head><body>",
        f"<h1>{tx('report.title', project=report.project)}</h1>",
        f"<p>{tx('summary.draft')}</p>",
        f"<p>{tx('drawing.title.hash', hash=report.spec_hash[:12])}</p>",
        f"<h2>{tx('report.cover')}</h2><table>",
    ]
    for f in report.cover:
        value = f.value if f.value is not None else t("tb.missing", lang)
        parts.append(_row([t(f"tb.{f.field}", lang), value]))
    parts.append("</table>")
    c = report.checks.counts()
    parts.append(f"<h2>{tx('report.findings')}</h2>")
    parts.append(f"<p>{tx('summary.counts', errors=c['error'], warnings=c['warning'], infos=c['info'])}</p>")
    if report.checks.rule_profile is not None:
        rp = report.checks.rule_profile
        status = t(f"rules.status.{rp.status}", lang)
        line = t(
            "summary.rule_profile",
            lang,
            name=rp.name,
            version=rp.version,
            status=status,
            verified=rp.rules_verified,
            total=rp.rules_total,
        )
        parts.append(f"<p>{escape(line)}</p>")
    for s in report.checks.skipped:
        line = t("summary.skipped", lang, rule=s.rule_id, reason=t(f"skip.{s.reason}", lang))
        parts.append(f'<p class="note">{escape(line)}</p>')
    if report.checks.findings:
        parts.append("<ul>" + "".join(f"<li>{escape(finding_line(f, lang))}</li>" for f in report.checks.findings))
        parts.append("</ul>")
    else:
        parts.append(f"<p>{tx('summary.none')}</p>")
    parts += [_table(table, lang) for table in report.tables]
    parts.append(f"<h2>{tx('report.sources')}</h2><table>")
    parts.append(
        _row([t("report.col.source", lang), t("report.col.verified", lang), t("report.col.used_for", lang)], "th")
    )
    for src in report.sources:
        flag = t("report.verified" if src.verified else "report.unverified", lang)
        parts.append(_row([src.source, flag, ", ".join(src.used_for)]))
    parts.append("</table>")
    if report.pending:
        parts.append(f"<h2>{tx('report.pending')}</h2><ul>")
        parts += [f"<li>{tx(key)}</li>" for key in report.pending]
        parts.append("</ul>")
    parts.append("</body></html>")
    return "\n".join(parts) + "\n"
