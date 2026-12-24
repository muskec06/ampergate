# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.report import Finding, Report, findings_json, sort_findings, summary_text
from ampergate.report.write import SUMMARY_MAX_LINES, fmt_number
from ampergate.rules.builtin import run_checks
from ampergate.spec import parse_spec

ROOT = Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "apartment-block.yaml"
GOLDEN = ROOT / "tests" / "golden"


def data(limit: float | None) -> dict[str, Any]:
    d: dict[str, Any] = {
        "project": {"name": "T", "profile": "none", "power_factor": 1.0},
        "supply": {"voltage_v": 400, "phases": 3, "system": "TN-S"},
        "panels": [
            {"id": "main", "name": "Main", "circuits": [{"id": "a", "kind": "socket", "power_w": 3000}]},
            {"id": "empty", "name": "Empty", "parent": "main"},
        ],
    }
    if limit is not None:
        d["limits"] = {"phase_imbalance_pct": {"value": limit, "source": "test", "verified": False}}
    return d


def report(limit: float | None) -> Report:
    spec = parse_spec(data(limit))
    return run_checks(spec, calculate(spec))


def finding(rule: str, sev: Any, element: str) -> Finding:
    return Finding(
        rule_id=rule, severity=sev, element_id=element, value=None, limit=None, unit=None, source="s", verified=True
    )


def test_empty_panel_and_skip() -> None:
    r = report(None)
    assert [(f.rule_id, f.element_id) for f in r.findings] == [("AG-SPEC-001", "empty")]
    assert [s.rule_id for s in r.skipped] == ["AG-BAL-001", "AG-SEL", "AG-VD-001"]
    assert "not checked: AG-BAL-001 (no limit in the rule profile or the spec)" in summary_text(r, "en")


def test_imbalance_finding() -> None:
    """3000 W on one phase: mean 1000, deviation 2000 -> 200 %; limit 50 % -> finding."""
    r = report(50)
    bal = [f for f in r.findings if f.rule_id == "AG-BAL-001"]
    assert len(bal) == 1 and bal[0].value == 200 and bal[0].limit == 50 and not bal[0].verified
    assert "(unverified)" in summary_text(r, "en")
    assert "(doğrulanmadı)" in summary_text(r, "tr")
    assert not [f for f in report(250).findings if f.rule_id == "AG-BAL-001"]


def test_order_and_exit_code() -> None:
    fs = sort_findings([finding("B", "info", "a"), finding("Z", "error", "b"), finding("A", "warning", "c")])
    assert [f.severity for f in fs] == ["error", "warning", "info"]
    r = Report(spec_hash="h", project="p", profile="p", findings=fs, skipped=[])
    assert r.exit_code() == 1
    assert r.model_copy(update={"findings": fs[1:]}).exit_code() == 0


def test_summary_line_limit() -> None:
    fs = [finding("AG-SPEC-001", "warning", f"p{n:02d}") for n in range(50)]
    r = Report(spec_hash="h", project="p", profile="p", findings=fs, skipped=[])
    text = summary_text(r, "en")
    assert len(text.splitlines()) == SUMMARY_MAX_LINES
    assert text.splitlines()[-1].startswith("... ")


@pytest.mark.parametrize(("value", "text"), [(10.0, "10"), (15.981, "15.98"), (0.5, "0.5"), (-0.001, "0")])
def test_fmt_number(value: float, text: str) -> None:
    assert fmt_number(value) == text


@pytest.mark.parametrize("lang", ["en", "tr"])
def test_cli_check_golden(tmp_path: Path, lang: str) -> None:
    result = CliRunner().invoke(app, ["check", str(EXAMPLE), "--lang", lang, "--out", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert (tmp_path / "findings.json").read_bytes() == (GOLDEN / "apartment-block.findings.json").read_bytes()
    summary = (tmp_path / "summary.txt").read_bytes()
    assert summary == (GOLDEN / f"apartment-block.summary.{lang}.txt").read_bytes()
    first = findings_json(report(50))
    assert first == findings_json(report(50))


def test_cli_check_errors(tmp_path: Path) -> None:
    runner = CliRunner()
    assert runner.invoke(app, ["check", str(EXAMPLE), "--lang", "de"]).exit_code == 2
    assert runner.invoke(app, ["check", str(tmp_path / "missing.yaml")]).exit_code == 2
