# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""findings.json and summary.txt."""

from __future__ import annotations

import json

from ampergate.i18n import t
from ampergate.report.model import Finding, Report

SUMMARY_MAX_LINES = 30


def findings_json(report: Report) -> str:
    """Language-independent findings with sorted keys and a fixed finding order."""
    data = report.model_dump(mode="json")
    data["counts"] = report.counts()
    return json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def fmt_number(value: float) -> str:
    """Up to two decimals, trailing zeros removed."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def finding_line(f: Finding, lang: str) -> str:
    value = fmt_number(f.value) if f.value is not None else ""
    parts = [
        t(f"severity.{f.severity}", lang),
        f.rule_id,
        t(f"rule.{f.rule_id}", lang, element=f.element_id, value=value, unit=f.unit or ""),
    ]
    detail: list[str] = []
    if f.limit is not None:
        detail.append(t("summary.limit", lang, limit=fmt_number(f.limit), unit=f.unit or "").strip())
    detail.append(t("summary.source", lang, source=f.source))
    if not f.verified:
        detail.append(t("summary.unverified", lang))
    return f"{' '.join(parts)} [{'; '.join(detail)}]"


def summary_text(report: Report, lang: str) -> str:
    """At most SUMMARY_MAX_LINES lines: title, counts, skipped checks, one line per finding."""
    c = report.counts()
    head = [
        t("summary.title", lang, project=report.project),
        t("summary.draft", lang),
        t("summary.counts", lang, errors=c["error"], warnings=c["warning"], infos=c["info"]),
    ]
    if report.data_pack is not None:
        pk = report.data_pack
        status = t(f"pack.status.{pk.status}", lang)
        head.append(t("summary.data_pack", lang, name=pk.name, version=pk.version, status=status).rstrip())
    if report.rule_profile is not None:
        rp = report.rule_profile
        head.append(
            t(
                "summary.rule_profile",
                lang,
                name=rp.name,
                version=rp.version,
                status=t(f"rules.status.{rp.status}", lang),
                verified=rp.rules_verified,
                total=rp.rules_total,
            )
        )
    if report.not_calculated:
        ids = report.not_calculated
        shown = ", ".join(ids[:5]) + (", ..." if len(ids) > 5 else "")
        head.append(t("summary.vd_missing", lang, count=len(ids), ids=shown))
    head += [t("summary.skipped", lang, rule=s.rule_id, reason=t(f"skip.{s.reason}", lang)) for s in report.skipped]
    lines = [finding_line(f, lang) for f in report.findings] or [t("summary.none", lang)]
    room = SUMMARY_MAX_LINES - len(head)
    if len(lines) > room:
        rest = len(lines) - (room - 1)
        lines = [*lines[: room - 1], t("summary.more", lang, count=rest)]
    return "\n".join(head + lines) + "\n"
