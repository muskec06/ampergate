# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Drawing-vs-calculation diff on the synthetic riser with seeded differences."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.importer.diff import audit, audit_table
from ampergate.importer.draft import build_draft
from ampergate.importer.dxf import read_dxf
from ampergate.importer.extract import extract
from ampergate.rules.builtin import run_checks
from ampergate.spec.edit import dump_yaml
from ampergate.spec.load import parse_spec
from tests.dxf_fixtures import riser_dxf

DEFAULTS = {
    "cable_type_1ph": "cu-demo-3c",
    "cable_type_3ph": "cu-demo-5c",
    "breaker_series": ["mcb-demo-c", "mccb-demo"],
    "installation": "demo-b",
}
PACK = {"profile": "illustrative", "data_pack": "illustrative", "defaults": DEFAULTS}


def confirmed() -> dict[str, object]:
    draft = build_draft(extract(read_dxf(riser_dxf())), name="fixture")
    spec = draft.spec
    spec["project"] = {**spec["project"], **PACK, "import_status": "confirmed"}
    return spec


def test_seeded_differences() -> None:
    spec = parse_spec(confirmed())
    calc = calculate(spec)
    stated = build_draft(extract(read_dxf(riser_dxf())), name="fixture").stated
    rows = {(r.element, r.quantity): r for r in audit(stated, calc, run_checks(spec, calc))}
    assert set(rows) >= {
        ("ana-c1", "breaker_a"),
        ("ana-c1", "cable_mm2"),
        ("ana-c1", "vdrop_pct"),
        ("ana-c2", "cable_mm2"),
    }
    for (element, quantity), r in rows.items():
        if element == "ana-c3":  # spare in the draft: nothing calculated to compare with
            assert r.calculated is None and r.difference is None
            continue
        assert r.calculated is not None, (element, quantity)
        assert r.difference == round(r.stated - r.calculated, 6)
    sel = calc.selection
    assert sel is not None
    assert rows[("ana-c1", "breaker_a")].calculated == sel.items["ana-c1"].breaker.rated_a  # type: ignore[union-attr]
    assert rows[("ana-c1", "breaker_a")].stated == 16.0
    assert any(r.difference not in (None, 0) for r in rows.values())  # the fixture states other values


def test_table_and_cli(tmp_path: Path) -> None:
    table = audit_table([])
    assert table.name == "audit" and table.rows == []
    src = tmp_path / "riser.dxf"
    src.write_text(riser_dxf(), encoding="utf-8")
    spec = tmp_path / "spec.yaml"
    spec.write_text(dump_yaml(confirmed()), encoding="utf-8")
    res = CliRunner().invoke(
        app, ["audit", str(src), "--spec", str(spec), "--lang", "tr", "--out", str(tmp_path / "a")]
    )
    assert res.exit_code == 0, res.output
    rows = json.loads((tmp_path / "a" / "audit.json").read_text(encoding="utf-8"))
    assert len(rows) >= 4
    assert (tmp_path / "a" / "audit.tr.xlsx").is_file() and (tmp_path / "a" / "audit-1.tr.svg").is_file()
    draft = tmp_path / "draft.yaml"
    d = confirmed()
    d["project"] = {**d["project"], "import_status": "draft"}  # type: ignore[dict-item]
    draft.write_text(dump_yaml(d), encoding="utf-8")
    res = CliRunner().invoke(app, ["audit", str(src), "--spec", str(draft), "--out", str(tmp_path / "b")])
    assert res.exit_code == 2
