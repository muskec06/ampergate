# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# ezdxf ships incomplete type hints; strict unknown-type checks are relaxed for this test file.
# pyright: reportUnknownMemberType=false, reportUnknownArgumentType=false, reportPrivateImportUsage=false
"""Extraction from a synthetic third-party-style DXF (written here, not copied from a drawing)."""

from __future__ import annotations

import io
import json
from pathlib import Path

import ezdxf
from typer.testing import CliRunner

from ampergate.cli import app
from ampergate.importer.dxf import read_dxf
from ampergate.importer.extract import extract, load_rules, match_text


def fixture_dxf() -> str:
    doc = ezdxf.new("R2010")
    for name in ("SIGORTA", "PANO", "LOGO"):
        blk = doc.blocks.new(name)
        blk.add_circle((0, 0), 2)
        blk.add_attdef("IN", (0, 0))
    msp = doc.modelspace()
    texts = ["DAİRE 1", "W-OTOMAT C16", "NYM 3x2,5 mm2", "L=25 m", "P=1,2 kW", "%e=1.8", "Kat 1"]
    for i, text in enumerate(texts):
        msp.add_text(text, dxfattribs={"layer": "YAZI", "insert": (10, 10 * i)})
    ins = msp.add_blockref("SIGORTA", (50, 0), dxfattribs={"layer": "SEMBOL"})
    ins.add_attrib("IN", "25", (50, 0))
    msp.add_blockref("PANO", (80, 0), dxfattribs={"layer": "SEMBOL"})
    msp.add_blockref("LOGO", (0, 100))
    msp.add_lwpolyline([(0, 0), (100, 0), (100, 50)])
    stream = io.StringIO()
    doc.write(stream)
    return stream.getvalue()


def test_text_rules() -> None:
    rules = load_rules()
    found = [(m.kind, m.values) for m in match_text("NYY 4x16+10 L=40 m C32 7,5 kW", rules)]
    assert found == [
        ("cable", {"cores": 4.0, "mm2": 16.0, "pe_mm2": 10.0}),
        ("length", {"length_m": 40.0}),
        ("breaker", {"curve": "C", "rated_a": 32.0}),
        ("power", {"power_w": 7500.0}),
    ]


def test_fixture_counts() -> None:
    result = extract(read_dxf(fixture_dxf()))
    assert result.counts == {
        "breaker": 2,
        "cable": 1,
        "length": 1,
        "panel": 1,
        "power": 1,
        "unknown": 3,
        "voltage_drop": 1,
    }
    unknown = sorted(result.items[i].raw for i in result.unknown)
    assert unknown == ["DAİRE 1", "Kat 1", "LOGO"]
    sigorta = next(i for i in result.items if i.raw == "SIGORTA")
    assert sigorta.matches[0].values == {"rated_a": 25.0} and (sigorta.x, sigorta.y) == (50.0, 0.0)
    assert all(i.layer for i in result.items)


def test_cli(tmp_path: Path) -> None:
    src = tmp_path / "third-party.dxf"
    src.write_text(fixture_dxf(), encoding="utf-8")
    out = tmp_path / "x.json"
    res = CliRunner().invoke(app, ["extract-dxf", str(src), "--out", str(out)])
    assert res.exit_code == 0, res.output
    assert "unknown 3" in res.output
    assert len(json.loads(out.read_text(encoding="utf-8"))["items"]) == 10
