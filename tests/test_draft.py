# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Draft spec from an extracted DXF: grouping, sources with confidence, confirmation gate."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from typer.testing import CliRunner

from ampergate.cli import app
from ampergate.importer.draft import Draft, build_draft
from ampergate.importer.dxf import read_dxf
from ampergate.importer.extract import extract
from ampergate.mcp_server import handle
from ampergate.spec.load import parse_spec
from tests.dxf_fixtures import riser_dxf


def draft() -> Draft:
    return build_draft(extract(read_dxf(riser_dxf())), name="fixture")


def test_grouping_and_values() -> None:
    d = draft()
    spec = parse_spec(d.spec)
    assert [p.id for p in spec.panels] == ["ana", "daire"]
    assert {c.id: (c.power_w, c.length_m, c.kind) for c in spec.circuits} == {
        "ana-c1": (1200.0, 25.0, "fixed-load"),
        "ana-c2": (7500.0, 30.0, "fixed-load"),
        "ana-c3": (None, None, "spare"),
        "daire-c1": (2000.0, 12.0, "fixed-load"),
    }
    assert next(c for c in spec.circuits if c.id == "ana-c2").phase == "L123"
    stated = {(s.element, s.kind): s.values for s in d.stated}
    assert stated[("ana-c1", "breaker")] == {"curve": "C", "rated_a": 16.0}
    assert stated[("ana-c2", "cable")] == {"cores": 5.0, "mm2": 4.0}
    assert stated[("ana-c1", "voltage_drop")] == {"pct": 1.8}


def test_sources_and_unmapped() -> None:
    d = draft()
    by_path = {s.path: s for s in d.sources}
    assert by_path["panels/ana/circuits/c1/power_w"].confidence == "pattern"
    assert by_path["panels/ana/circuits/c1/power_w"].raw == "P=1,2 kW"
    assert by_path["panels/ana"].confidence == "attribute"
    assert by_path["supply/voltage_v"].confidence == "guessed"
    assert by_path["panels/daire/parent"].confidence == "guessed"
    assert sorted(u.split(": ", 1)[1] for u in d.unmapped) == ["Kolon şeması", "LOGO"]
    assert d.counts()["unmapped"] == 2


def test_cli_and_confirmation(tmp_path: Path) -> None:
    src = tmp_path / "riser.dxf"
    src.write_text(riser_dxf(), encoding="utf-8")
    out = tmp_path / "draft.yaml"
    runner = CliRunner()
    res = runner.invoke(app, ["draft-spec", str(src), "--out", str(out)])
    assert res.exit_code == 0, res.output
    side = json.loads((tmp_path / "draft.sources.json").read_text(encoding="utf-8"))
    assert {"sources", "stated", "unmapped"} <= set(side)
    res = runner.invoke(app, ["check", str(out), "--out", str(tmp_path / "c")])
    assert res.exit_code == 2 and "import_status" in res.output
    call = {"name": "check", "arguments": {"spec_path": str(out)}}
    mcp = handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": call})
    assert mcp is not None and mcp["result"]["isError"]
    res = runner.invoke(app, ["spec", "patch", str(out), "--out", str(out), "--set", "project.import_status=confirmed"])
    assert res.exit_code == 0, res.output
    assert yaml.safe_load(out.read_text(encoding="utf-8"))["project"]["import_status"] == "confirmed"
    res = runner.invoke(app, ["check", str(out), "--out", str(tmp_path / "c")])
    assert res.exit_code in (0, 1), res.output
