# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Calculation report (hesap raporu): HTML goldens, XLSX sheets, sources with verified flags, determinism."""

from __future__ import annotations

import io
from pathlib import Path

import openpyxl
from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.report.calcreport import build_report
from ampergate.spec import load_spec

ROOT = Path(__file__).parent.parent
GOLDEN = Path(__file__).parent / "golden"


def test_golden_and_cli(tmp_path: Path) -> None:
    for example, lang in (("apartment-block", "en"), ("apartment-block-tr", "tr")):
        spec = ROOT / "examples" / f"{example}.yaml"
        for out in (tmp_path / "a", tmp_path / "b"):
            result = CliRunner().invoke(app, ["report", str(spec), "--lang", lang, "--out", str(out)])
            assert result.exit_code == 0, result.output
        html = (tmp_path / "a" / f"report.{lang}.html").read_bytes()
        assert html == (GOLDEN / f"{example}.report.{lang}.html").read_bytes()
        xlsx = (tmp_path / "a" / f"report.{lang}.xlsx").read_bytes()
        assert xlsx == (tmp_path / "b" / f"report.{lang}.xlsx").read_bytes()


def test_xlsx_sheets(tmp_path: Path) -> None:
    spec = ROOT / "examples" / "apartment-block.yaml"
    CliRunner().invoke(app, ["report", str(spec), "--lang", "en", "--out", str(tmp_path)])
    wb = openpyxl.load_workbook(io.BytesIO((tmp_path / "report.en.xlsx").read_bytes()))
    assert wb.sheetnames == [
        "Cover",
        "Findings",
        "Load schedule",
        "Voltage drop",
        "Compensation",
        "Earthing",
        "Lighting",
        "Lightning protection",
        "Panel modules",
        "Main panel devices",
        "Short-circuit",
        "Selectivity",
        "Generator",
        "Weak current",
        "Plumbing",
        "Bill of materials",
        "Labels",
        "Sources",
    ]


def test_sources() -> None:
    spec = load_spec(ROOT / "examples" / "apartment-block-tr.yaml")
    report = build_report(spec, calculate(spec))
    used = {u: s for s in report.sources for u in s.used_for}
    for key in ("formula.earthing", "formula.lighting", "formula.compensation", "site.soil_resistivity"):
        assert key in used and not used[key].verified
    assert any(u.startswith("limits.voltage_drop_pct") for u in used)
    assert any(u.startswith("demand_methods.") for u in used)
    assert report.pending == []
    assert "lightning.max_mesh_m" in used
    assert report.cover[0].field == "project.name"
