# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Spec describe and patch by element id: locate, set, remove, validation, CLI round trip."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from ampergate.cli import app
from ampergate.spec import SpecError, load_spec
from ampergate.spec.edit import Edit, EditError, apply_edits, locate, parse_set

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def data() -> object:
    return yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))


def test_locate() -> None:
    d = data()
    assert locate(d, "main")[0] == "panels"
    assert locate(d, "common-l1")[-2] == "circuits"
    assert locate(d, "r-office")[0] == "rooms"
    assert locate(d, "e-rod1")[:2] == ["earthing", "electrodes"]
    assert locate(d, "lightning") == ["lightning"]
    assert locate(d, "flat") == ["panel_templates", "flat"]
    with pytest.raises(EditError, match="template"):
        locate(d, "floor1-1-l1")
    with pytest.raises(EditError):
        locate(d, "nope")


def test_set_and_remove() -> None:
    patched, spec = apply_edits(
        data(), [parse_set("common-l1.length_m=80"), parse_set("r-office.required_lux.value=300")]
    )
    assert next(c for c in spec.circuits if c.id == "common-l1").length_m == 80
    assert next(r for r in spec.rooms if r.id == "r-office").required_lux.value == 300
    _, spec = apply_edits(patched, [Edit(op="remove", element="e-rod1")])
    assert [e.id for e in spec.earthing.electrodes] == ["e-found"]


def test_invalid_patch_raises() -> None:
    with pytest.raises(SpecError):
        apply_edits(data(), [parse_set("common-l1.kind=bogus")])
    with pytest.raises(EditError):
        parse_set("no-field=1")
    with pytest.raises(EditError):
        apply_edits(data(), [Edit(op="remove", element="lightning")])


def test_cli(tmp_path: Path) -> None:
    runner = CliRunner()
    res = runner.invoke(app, ["spec", "describe", str(EXAMPLE), "common-l1"])
    assert res.exit_code == 0, res.output
    out = json.loads(res.output)
    assert "/circuits/" in out["path"]
    assert out["calc"]["circuit"]["panel_id"] == "common"
    target = tmp_path / "p.yaml"
    res = runner.invoke(
        app, ["spec", "patch", str(EXAMPLE), "--out", str(target), "--set", "lightning.down_conductors=3"]
    )
    assert res.exit_code == 0, res.output
    lp = load_spec(target).lightning
    assert lp is not None and lp.down_conductors == 3
    res = runner.invoke(app, ["spec", "describe", str(target), "lightning"])
    assert json.loads(res.output)["findings"][0]["rule_id"] == "AG-LPS-001"
    res = runner.invoke(app, ["spec", "patch", str(EXAMPLE), "--out", str(target), "--set", "common-l1.kind=bogus"])
    assert res.exit_code == 2
