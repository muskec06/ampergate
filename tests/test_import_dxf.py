# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# ezdxf ships incomplete type hints; strict unknown-type checks are relaxed for this test file.
# pyright: reportUnknownMemberType=false, reportUnknownArgumentType=false, reportPrivateImportUsage=false
"""Own-DXF round trip: every sheet ampergate draws reads back with the same texts, blocks and ids."""

from __future__ import annotations

import io
import json
from pathlib import Path

import ezdxf
import pytest
from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.data import load_pack
from ampergate.drawing.model import Drawing
from ampergate.importer.dxf import read_dxf, round_trip_diff
from ampergate.layout.compensation import layout_compensation
from ampergate.layout.earthing import layout_earthing
from ampergate.layout.lightning import layout_lightning
from ampergate.layout.panel_front import layout_panel_front
from ampergate.layout.riser import layout_riser
from ampergate.layout.rows import layout_rows
from ampergate.layout.tables import build_tables, layout_tables
from ampergate.render.dxf import render_dxf
from ampergate.rules.builtin import canonical_json
from ampergate.spec import load_spec

ROOT = Path(__file__).parent.parent
EXAMPLES = [ROOT / "examples" / "apartment-block.yaml", ROOT / "examples" / "apartment-block-tr.yaml"]


def sheets(path: Path) -> list[tuple[str, Drawing]]:
    spec = load_spec(path)
    calc = calculate(spec)
    out: list[tuple[str, Drawing]] = [("riser", layout_riser(spec, calc))]
    out += [("compensation", d) for d in [layout_compensation(spec, calc)] if d is not None]
    out += [("earthing", d) for d in [layout_earthing(spec, calc)] if d is not None]
    out += [("lightning", d) for d in [layout_lightning(spec, calc)] if d is not None]
    for table in build_tables(spec, calc):
        out += [(f"table-{table.name}-{i}", d) for i, d in enumerate(layout_tables(spec, table), 1)]
    assert spec.project.data_pack is not None
    pack = load_pack(spec.project.data_pack)
    for pid, rows in layout_rows(spec, calc, pack).items():
        out.append((f"panel-{pid}", layout_panel_front(spec, calc, pack, rows)))
    return out


@pytest.mark.parametrize("example", EXAMPLES, ids=[p.stem for p in EXAMPLES])
def test_round_trip_all_sheets(example: Path) -> None:
    spec = load_spec(example)
    payload = canonical_json(spec)
    found = sheets(example)
    assert len(found) > 20
    for name, drawing in found:
        for lang in ("en", "tr"):
            sheet = read_dxf(render_dxf(drawing, lang, spec_json=payload))
            assert round_trip_diff(drawing, sheet, lang) == [], (name, lang)
            assert sheet.spec_json == payload and sheet.spec_hash == drawing.spec_hash
            assert all(t.role is not None for t in sheet.texts)


def test_foreign_dxf_has_no_ids(tmp_path: Path) -> None:
    doc = ezdxf.new("R2010")
    doc.modelspace().add_text("MCB 16A", dxfattribs={"layer": "TEXT"})
    doc.modelspace().add_line((0, 0), (10, 0))
    stream = io.StringIO()
    doc.write(stream)
    sheet = read_dxf(stream.getvalue())
    assert [(t.ref, t.role, t.text) for t in sheet.texts] == [(None, None, "MCB 16A")]
    assert sheet.other == {"LINE": 1} and sheet.spec_json is None


def test_cli(tmp_path: Path) -> None:
    runner = CliRunner()
    res = runner.invoke(app, ["riser", str(EXAMPLES[0]), "--out", str(tmp_path)])
    assert res.exit_code == 0, res.output
    out = tmp_path / "riser.json"
    res = runner.invoke(app, ["import-dxf", str(tmp_path / "riser.en.dxf"), "--out", str(out)])
    assert res.exit_code == 0, res.output
    assert "embedded spec: yes" in res.output
    data = json.loads(out.read_text(encoding="utf-8"))
    assert {t["ref"] for t in data["texts"]} >= {"main", "common"}
