# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Project sheet set (phase 14)."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.drawing.model import Table, Text
from ampergate.layout.sheetset import SetSheet, build_set
from ampergate.spec import load_spec

ROOT = Path(__file__).parent.parent
APARTMENT = ROOT / "examples" / "apartment-block.yaml"
OFFICE = ROOT / "examples" / "substation-office.yaml"
GOLDEN = ROOT / "tests" / "golden"


def _sheet_fields(sheets: list[SetSheet]) -> list[str]:
    out: list[str] = []
    for s in sheets:
        found = [i.content.args for i in s.drawing.items if isinstance(i, Text) and i.content.key == "tb.sheet_of"]
        assert len(found) == 1, s.key
        out.append(f"{found[0]['page']} / {found[0]['pages']}")
    return out


def test_set_numbering_and_order() -> None:
    spec = load_spec(APARTMENT)
    sheets = build_set(spec, calculate(spec))
    assert len(sheets) == 37
    assert [s.key for s in sheets[:3]] == ["cover", "riser", "table-load_schedule-1"]
    assert sheets[-1].key == "pl-dr" and sheets[-1].number == "E-37"
    assert _sheet_fields(sheets) == [f"E-{i:02d} / 37" for i in range(1, 38)]
    register = [r for i in sheets[0].drawing.items if isinstance(i, Table) for r in i.rows]
    assert [r[0].literal for r in register] == [s.number for s in sheets[1:]]
    assert {r[2].literal for r in register} <= {"A4", "A3", "A2"}


def test_office_set_and_prefix() -> None:
    spec = load_spec(OFFICE)
    spec = spec.model_copy(update={"document": spec.document.model_copy(update={"drawing_prefix": "EL"})})
    sheets = build_set(spec, calculate(spec))
    assert len(sheets) == 16 and sheets[-1].key == "substation-sld" and sheets[-1].number == "EL-16"


def test_cli_set_golden_and_describe(tmp_path: Path) -> None:
    res = CliRunner().invoke(app, ["project-set", str(APARTMENT), "--out", str(tmp_path)])
    assert res.exit_code == 0, res.output
    for name in ("set.json", "E-01-cover.agd.json"):
        assert (tmp_path / name).read_bytes() == (GOLDEN / f"apartment-block.{name}").read_bytes(), name
    doc = json.loads((tmp_path / "set.json").read_text(encoding="utf-8"))
    assert len(doc["sheets"]) == 37
    assert all((tmp_path / f["file"]).is_file() for s in doc["sheets"] for f in s["files"])
    assert [p["file"] for p in doc["pdf"]] == ["set.en.pdf", "set.tr.pdf"]
    res = CliRunner().invoke(app, ["describe", str(tmp_path / "E-01-cover.agd.json")])
    assert "inside sheet: yes" in res.output and "text over box: none" in res.output


def test_set_pdf_and_hashes(tmp_path: Path) -> None:
    import hashlib

    res = CliRunner().invoke(app, ["project-set", str(OFFICE), "--out", str(tmp_path), "--lang", "tr"])
    assert res.exit_code == 0, res.output
    doc = json.loads((tmp_path / "set.json").read_text(encoding="utf-8"))
    assert [p["file"] for p in doc["pdf"]] == ["set.tr.pdf"]
    pdf = (tmp_path / "set.tr.pdf").read_bytes()
    assert b"/Count 16" in pdf and b"/Outlines" in pdf
    for entry in [*doc["pdf"], *(f for s in doc["sheets"] for f in s["files"])]:
        assert hashlib.sha256((tmp_path / entry["file"]).read_bytes()).hexdigest() == entry["sha256"]


def test_rerun_removes_only_the_old_set(tmp_path: Path) -> None:
    run = CliRunner()
    assert run.invoke(app, ["project-set", str(APARTMENT), "--out", str(tmp_path)]).exit_code == 0
    edited, own = tmp_path / "E-37-pl-dr.en.svg", tmp_path / "notes.txt"
    edited.write_text("changed by hand", encoding="utf-8")
    own.write_text("mine", encoding="utf-8")
    assert run.invoke(app, ["project-set", str(OFFICE), "--out", str(tmp_path)]).exit_code == 0
    doc = json.loads((tmp_path / "set.json").read_text(encoding="utf-8"))
    listed = {f["file"] for s in doc["sheets"] for f in s["files"]} | {p["file"] for p in doc["pdf"]}
    assert {p.name for p in tmp_path.iterdir()} == listed | {"set.json", edited.name, own.name}
