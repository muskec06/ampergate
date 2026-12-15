# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.data import DataPackError, list_packs, load_pack
from ampergate.data.load import REPO_DATA
from ampergate.report import summary_text
from ampergate.rules.builtin import run_checks
from ampergate.spec import SpecError, parse_spec

HEADER: dict[str, Any] = {
    "name": "tpack",
    "version": "1",
    "source": "test",
    "license": "test",
    "verified": False,
    "illustrative": True,
}
CABLES: dict[str, Any] = {
    "installation_methods": {"m1": {"description": "method 1"}},
    "cable_types": {
        "c3": {
            "description": "cable",
            "conductor": "cu",
            "insulation": "x",
            "cores": 3,
            "sizes": [
                {"mm2": 1.5, "r_ohm_per_km": 12, "ampacity_a": {"m1": 10}},
                {"mm2": 2.5, "r_ohm_per_km": 7.2, "ampacity_a": {"m1": 15}},
            ],
        }
    },
}


def make_pack(base: Path, header: dict[str, Any], cables: dict[str, Any] | None = None) -> Path:
    folder = base / header.get("name", "tpack")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "pack.yaml").write_text(json.dumps(header), encoding="utf-8")
    if cables is not None:
        (folder / "cables.yaml").write_text(json.dumps(cables), encoding="utf-8")
    return folder


@pytest.fixture
def packs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("AMPERGATE_DATA_PATH", str(tmp_path))
    return tmp_path


def test_illustrative_pack() -> None:
    pack = load_pack("illustrative")
    assert pack.status() == "illustrative"
    assert not pack.header.verified
    assert set(pack.installation_methods) == {"demo-a", "demo-b"}
    assert pack.breaker_series["mcb-demo-c"].rated_a[0] == 6
    assert "illustrative" in list_packs()
    assert (REPO_DATA / "illustrative" / "pack.yaml").is_file()


def test_custom_pack_loads(packs: Path) -> None:
    make_pack(packs, HEADER, CABLES)
    pack = load_pack("tpack")
    assert pack.cable_types["c3"].sizes[1].ampacity_a == {"m1": 15}


@pytest.mark.parametrize("key", ["source", "license"])
def test_missing_source_or_license(packs: Path, key: str) -> None:
    header = {k: v for k, v in HEADER.items() if k != key}
    make_pack(packs, header)
    with pytest.raises(DataPackError, match=f"pack tpack: {key}: Field required"):
        load_pack("tpack")


def test_empty_source_rejected(packs: Path) -> None:
    make_pack(packs, {**HEADER, "source": ""})
    with pytest.raises(DataPackError, match="source"):
        load_pack("tpack")


def test_name_mismatch(packs: Path) -> None:
    folder = make_pack(packs, HEADER)
    folder.rename(packs / "other")
    with pytest.raises(DataPackError, match="differs from the folder name"):
        load_pack("other")


def test_unknown_method_and_order(packs: Path) -> None:
    cables = copy.deepcopy(CABLES)
    cables["cable_types"]["c3"]["sizes"][0]["ampacity_a"] = {"zz": 1}
    make_pack(packs, HEADER, cables)
    with pytest.raises(DataPackError, match="unknown installation method"):
        load_pack("tpack")
    cables = copy.deepcopy(CABLES)
    cables["cable_types"]["c3"]["sizes"].reverse()
    make_pack(packs, HEADER, cables)
    with pytest.raises(DataPackError, match="ascending"):
        load_pack("tpack")


def test_unknown_pack() -> None:
    with pytest.raises(DataPackError, match="not found"):
        load_pack("no-such-pack")


def spec_data(installation: str, pack: str = "illustrative") -> dict[str, Any]:
    return {
        "project": {"name": "T", "profile": "none", "power_factor": 1.0, "data_pack": pack},
        "supply": {"voltage_v": 400, "phases": 3, "system": "TN-S"},
        "panels": [
            {
                "id": "main",
                "name": "Main",
                "circuits": [{"id": "a", "kind": "socket", "power_w": 1, "installation": "demo-a"}],
            },
            {
                "id": "sub",
                "name": "Sub",
                "parent": "main",
                "feeder": {"length_m": 5, "installation": installation},
                "declared_power_w": 1,
            },
        ],
    }


def test_installation_keys() -> None:
    assert parse_spec(spec_data("demo-b")).panel("sub").feeder is not None
    with pytest.raises(SpecError) as info:
        parse_spec(spec_data("nope"))
    assert info.value.lines == ["panels[sub].feeder.installation: 'nope' not in pack illustrative"]
    with pytest.raises(SpecError, match=r"project\.data_pack: pack missing: not found"):
        parse_spec(spec_data("demo-b", pack="missing"))


@pytest.mark.parametrize(
    ("lang", "text"), [("en", "(illustrative values, unverified)"), ("tr", "(örnek değerler, doğrulanmadı)")]
)
def test_summary_shows_status(lang: str, text: str) -> None:
    spec = parse_spec(spec_data("demo-b"))
    assert f"illustrative v1 {text}" in summary_text(run_checks(spec, calculate(spec)), lang)


def test_cli_data() -> None:
    runner = CliRunner()
    listed = runner.invoke(app, ["data", "list"])
    assert listed.exit_code == 0 and "illustrative  v1  illustrative" in listed.output
    shown = runner.invoke(app, ["data", "show", "illustrative"])
    assert shown.exit_code == 0 and "2 installation methods, 2 cable types, 3 breaker series" in shown.output
    assert runner.invoke(app, ["data", "show", "nope"]).exit_code == 2
