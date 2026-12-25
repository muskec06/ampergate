# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Catalogue devices section of data packs (phase 8 step 01)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ampergate.cli import app
from ampergate.data import DataPackError, load_pack, load_pack_dir

ROOT = Path(__file__).parent.parent


def test_illustrative_devices() -> None:
    pack = load_pack("illustrative")
    mccbs = sorted(d.rated_a for d in pack.devices.values() if d.kind == "mccb")
    assert mccbs == [100, 160, 250, 400, 630]
    assert all(d.source and not d.verified for d in pack.devices.values())


def _private(tmp: Path, row: str) -> Path:
    folder = tmp / "vendor-x"
    folder.mkdir()
    shutil.copy(ROOT / "data" / "illustrative" / "pack.yaml", folder / "pack.yaml")
    text = (folder / "pack.yaml").read_text(encoding="utf-8").replace("name: illustrative", "name: vendor-x")
    (folder / "pack.yaml").write_text(text, encoding="utf-8")
    (folder / "devices.yaml").write_text(f"devices:\n  d1: {row}\n", encoding="utf-8")
    return folder


ROW = "{vendor: v, series: s, kind: mccb, rated_a: 125, poles: 3, width_mm: 1, height_mm: 1, depth_mm: 1, source: c}"


def test_private_pack_on_search_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _private(tmp_path, ROW)
    monkeypatch.setenv("AMPERGATE_DATA_PATH", str(tmp_path))
    assert load_pack("vendor-x").devices["d1"].rated_a == 125
    res = CliRunner().invoke(app, ["data", "show", "vendor-x"])
    assert res.exit_code == 0 and "1 catalogue devices" in res.output


@pytest.mark.parametrize("bad", [ROW.replace("poles: 3", "poles: 5"), ROW.replace(", source: c", "")])
def test_invalid_rows(tmp_path: Path, bad: str) -> None:
    with pytest.raises(DataPackError):
        load_pack_dir(_private(tmp_path, bad))
