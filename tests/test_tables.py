# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# openpyxl ships no type hints.
# pyright: reportUnknownMemberType=false, reportUnknownArgumentType=false, reportUnknownVariableType=false
# pyright: reportMissingTypeStubs=false
from __future__ import annotations

import hashlib
import io
from pathlib import Path

import pytest
from openpyxl import load_workbook
from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.drawing import describe, dump_agd
from ampergate.drawing.model import Table, TextContent
from ampergate.layout.tables import TableData, build_tables, layout_tables
from ampergate.render.xlsx import render_xlsx
from ampergate.spec import load_spec

ROOT = Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "apartment-block.yaml"
GOLDEN = ROOT / "tests" / "golden"


def data() -> list[TableData]:
    spec = load_spec(EXAMPLE)
    return build_tables(spec, calculate(spec))


def test_rows() -> None:
    load, vd, comp, earth, light, lps, mods, main, sc, sel, gen, wc, pl, bom, labels = data()
    assert pl.name == "plumbing" and len(pl.rows) == 23
    assert wc.name == "weak_current" and len(wc.rows) == 23
    assert gen.name == "generator" and [r["device"] for r in gen.rows[-2:]] == ["gen-demo-20", "30 kVA"]
    assert sel.name == "selectivity" and len(sel.rows) == 76
    assert sc.name == "short_circuit" and sc.rows[0]["id"] == "main"
    assert main.name == "main_devices" and [r["device"] for r in main.rows] == ["mccb-demo-160-3p", "cu-demo-12x5"]
    assert comp.name == "compensation" and comp.rows[0]["steps"] == "5 kvar"
    assert earth.name == "earthing" and [r["id"] for r in earth.rows] == ["e-found", "e-rod1"]
    assert light.name == "lighting" and [r["count"] for r in light.rows] == [8, 8]
    assert lps.name == "lightning" and len(lps.rows) == 14
    main = next(r for r in mods.rows if r["panel"] == "main")
    assert bom.name == "bom" and labels.name == "labels"
    meters = [r for r in bom.rows if isinstance(r["item"], TextContent) and r["item"].key == "bom.item.meter"]
    assert [r["quantity"] for r in meters] == [10, 1]
    spec = load_spec(EXAMPLE)
    modules = calculate(spec).modules
    assert modules is not None
    assert len(labels.rows) == sum(len(pm.devices) for pm in modules.panels.values())
    assert mods.name == "panel_modules" and main["modules"] == 10 * (4 + 1) + 7 + 3 and main["spare_modules"] == 12
    assert (load.name, len(load.rows)) == ("load_schedule", 13 + 75)
    assert load.rows[0]["id"] == "main" and load.rows[0]["demand_w"] == pytest.approx(59784, abs=1)
    assert (vd.name, len(vd.rows)) == ("voltage_drop", 11 + 65)
    assert [n.key for n in vd.notes] == [
        "table.note.draft",
        "table.note.pack.illustrative",
        "table.note.formula_unverified",
        "table.note.limits_unverified",
    ]


def test_pages_repeat_header() -> None:
    spec = load_spec(EXAMPLE)
    pages = layout_tables(spec, data()[0])
    assert [len(next(i for i in p.items if isinstance(i, Table)).rows) for p in pages] == [40, 40, 8]
    headers = {tuple(c.header.key for c in next(i for i in p.items if isinstance(i, Table)).columns) for p in pages}
    assert len(headers) == 1
    for p in pages:
        text = describe(p)
        assert "inside sheet: yes" in text and "text over box: none" in text


@pytest.mark.parametrize(
    ("lang", "header", "sheet"), [("en", "Installed (W)", "Load schedule"), ("tr", "Kurulu (W)", "Yükleme cetveli")]
)
def test_xlsx(lang: str, header: str, sheet: str) -> None:
    blob = render_xlsx(data(), lang)
    assert blob == render_xlsx(data(), lang)
    wb = load_workbook(io.BytesIO(blob))
    assert wb.sheetnames[0] == sheet
    ws = wb.worksheets[0]
    assert ws.cell(row=1, column=4).value == header
    assert ws.cell(row=2, column=1).value == "main"
    assert isinstance(ws.cell(row=2, column=5).value, int | float)
    assert ws.cell(row=2, column=5).number_format == "0"
    assert len(wb.sheetnames) == 15


def test_golden_and_cli(tmp_path: Path) -> None:
    spec = load_spec(EXAMPLE)
    load, vd, *_ = data()
    assert dump_agd(layout_tables(spec, load)[0]) == (GOLDEN / "apartment-block.load-schedule-1.agd.json").read_text(
        encoding="utf-8"
    )
    assert dump_agd(layout_tables(spec, vd)[0]) == (GOLDEN / "apartment-block.voltage-drop-1.agd.json").read_text(
        encoding="utf-8"
    )
    result = CliRunner().invoke(app, ["tables", str(EXAMPLE), "--lang", "tr", "--out", str(tmp_path)])
    assert result.exit_code == 0, result.output
    names = sorted(p.name for p in tmp_path.iterdir())
    assert names.count("tables.tr.xlsx") == 1 and "voltage-drop-2.tr.dxf" in names and "load-schedule-3.tr.svg" in names
    digest = hashlib.sha256((tmp_path / "tables.tr.xlsx").read_bytes()).hexdigest()
    assert digest == (GOLDEN / "apartment-block.tables.tr.xlsx.sha256").read_text(encoding="utf-8").strip()
