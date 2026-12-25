# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError
from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.rules.builtin import run_checks
from ampergate.rules.model import Rule
from ampergate.rules.profile import ProfileError, list_profiles, load_profile, load_profile_dir
from ampergate.spec import SpecError, parse_spec

SRC = "test source"


def spec_data(profile: str, limit: float | None = None) -> dict[str, Any]:
    d: dict[str, Any] = {
        "project": {"name": "T", "profile": profile, "power_factor": 1.0},
        "supply": {"voltage_v": 400, "phases": 3, "system": "TN-S"},
        "panels": [{"id": "main", "name": "Main", "circuits": [{"id": "a", "kind": "socket", "power_w": 3000}]}],
    }
    if limit is not None:
        d["limits"] = {"phase_imbalance_pct": {"value": limit, "source": "spec source", "verified": False}}
    return d


def write_profile(base: Path, name: str, rules: list[dict[str, Any]], **header: Any) -> Path:
    folder = base / name
    folder.mkdir(parents=True)
    head = {"name": name, "version": "1", "description": "d", "status": "draft", "rule_files": ["r.yaml"], **header}
    (folder / "profile.yaml").write_text(json.dumps(head), encoding="utf-8")
    (folder / "r.yaml").write_text(json.dumps({"rules": rules}), encoding="utf-8")
    return folder


BAL = {"id": "T-BAL", "check": "phase_imbalance_pct", "value": 5.0, "unit": "%", "source": SRC, "verified": True}


@pytest.mark.parametrize(
    ("rule", "message"),
    [
        ({"check": "phase_imbalance_pct", "unit": "%"}, "value is required"),
        ({"check": "phase_imbalance_pct", "value": 1.0, "unit": "A"}, "unit must be"),
        ({"check": "voltage_drop_pct", "value": 1.0, "unit": "%", "scope": "segment"}, "applies_to is required"),
        ({"check": "voltage_drop_pct", "applies_to": "final", "value": 1.0, "unit": "%"}, "scope is required"),
        ({"check": "cable_breaker_coordination", "value": 1.0}, "value is not allowed"),
        ({"check": "min_cross_section_mm2", "applies_to": "final", "value": 1.5, "unit": "mm2"}, "'final'"),
        ({"check": "phase_imbalance_pct", "value": 1.0, "unit": "%", "applies_to": "socket"}, "not allowed"),
    ],
)
def test_rule_schema_errors(rule: dict[str, Any], message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        Rule.model_validate({"id": "X", "source": SRC, **rule})


def test_rule_needs_source() -> None:
    with pytest.raises(ValidationError):
        Rule.model_validate({"id": "X", "check": "cable_breaker_coordination"})


def test_shipped_profiles_load() -> None:
    names = list_profiles()
    assert {"none", "illustrative"} <= set(names)
    ill = load_profile("illustrative")
    assert ill.counts() == (0, 6)
    assert all(r.source for r in ill.rules)
    assert load_profile("none").rules == []


def test_profile_errors(tmp_path: Path) -> None:
    folder = write_profile(tmp_path, "dup", [BAL, {**BAL, "id": "T-BAL"}])
    with pytest.raises(ProfileError) as err:
        load_profile_dir(folder)
    assert any("used twice" in line for line in err.value.lines)
    assert any("a second rule sets phase_imbalance_pct" in line for line in err.value.lines)
    bad = write_profile(tmp_path, "bad", [{"id": "X", "check": "nope", "source": SRC}])
    with pytest.raises(ProfileError, match=r"r.yaml: rules.0.check"):
        load_profile_dir(bad)


def test_unknown_profile_is_spec_error() -> None:
    with pytest.raises(SpecError) as err:
        parse_spec(spec_data("no-such-profile"))
    assert err.value.lines[0].startswith("project.profile: profile no-such-profile: not found")


def test_profile_limit_and_spec_override(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    write_profile(tmp_path, "t", [BAL])
    monkeypatch.setenv("AMPERGATE_RULES_PATH", str(tmp_path))
    spec = parse_spec(spec_data("t"))
    assert spec.limits.phase_imbalance_pct is not None
    assert spec.limits.phase_imbalance_pct.value == 5.0
    assert spec.limit_origins == {"phase_imbalance_pct": "profile"}
    found = run_checks(spec, calculate(spec)).findings
    assert [(f.rule_id, f.limit, f.source, f.verified, f.limit_origin) for f in found] == [
        ("AG-BAL-001", 5.0, SRC, True, "profile")
    ]
    spec = parse_spec(spec_data("t", limit=200))
    assert spec.limit_origins == {"phase_imbalance_pct": "spec"}
    assert run_checks(spec, calculate(spec)).findings == []
    spec = parse_spec(spec_data("t", limit=50))
    found = run_checks(spec, calculate(spec)).findings
    assert [(f.limit, f.source, f.limit_origin) for f in found] == [(50, "spec source", "spec")]


def test_profile_data_pack_default(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    write_profile(tmp_path, "p", [], data_pack="illustrative")
    monkeypatch.setenv("AMPERGATE_RULES_PATH", str(tmp_path))
    assert parse_spec(spec_data("p")).project.data_pack == "illustrative"
    assert parse_spec(spec_data("none")).project.data_pack is None


def test_none_profile_skips_limit_checks() -> None:
    spec = parse_spec(spec_data("none"))
    rep = run_checks(spec, calculate(spec))
    assert "AG-BAL-001" in {s.rule_id for s in rep.skipped}


@pytest.mark.parametrize("lang", ["en", "tr"])
def test_cli_rules(lang: str) -> None:
    runner = CliRunner()
    res = runner.invoke(app, ["rules", "list"])
    assert res.exit_code == 0
    assert "illustrative  v1  illustrative  0/6" in res.output
    res = runner.invoke(app, ["rules", "show", "illustrative", "--lang", lang])
    assert res.exit_code == 0
    assert "IL-VD-FINAL  voltage_drop_pct.final 4 %" in res.output
    assert runner.invoke(app, ["rules", "show", "missing"]).exit_code == 2


def test_tr_interior_profile_is_draft_and_cited() -> None:
    prof = load_profile("tr-interior")
    assert prof.header.status == "draft"
    assert prof.counts() == (0, 14)
    assert len(prof.rules) == 12 and len(prof.demand_methods) == 2
    assert all(
        ("Elektrik İç Tesisleri Yönetmeliği" in r.source) != (r.check == "reactive_ratio_pct") for r in prof.rules
    )
    assert {r.key for r in prof.rules} >= {
        "voltage_drop_pct.lighting",
        "voltage_drop_pct.motor",
        "cable_breaker_coordination",
    }
    assert all(r.check != "phase_imbalance_pct" for r in prof.rules)


def test_example_under_tr_interior() -> None:
    root = Path(__file__).parent.parent
    data: dict[str, Any] = json.loads(
        json.dumps(yaml.safe_load((root / "examples" / "apartment-block.yaml").read_text()))
    )
    data["project"]["profile"] = "tr-interior"
    spec = parse_spec(data)
    rep = run_checks(spec, calculate(spec))
    assert rep.rule_profile is not None and rep.rule_profile.rules_total == 14
    assert {s.rule_id for s in rep.skipped} == {"AG-BAL-001", "AG-EARTH-001", "AG-SEL-101"}
    vd = [f for f in rep.findings if f.rule_id == "AG-VD-001"]
    assert vd and all(f.limit_origin == "profile" and not f.verified for f in vd)


def test_example_with_tr_demand_rules() -> None:
    root = Path(__file__).parent.parent
    text = (root / "examples" / "apartment-block.yaml").read_text(encoding="utf-8")
    data: dict[str, Any] = json.loads(json.dumps(yaml.safe_load(text)))
    data["project"]["profile"] = "tr-interior"
    data["panel_templates"]["flat"]["demand_method"] = "tr-flat"
    main = data["panels"][0]
    main.pop("demand_factor")
    main["demand_method"] = "tr-building"
    spec = parse_spec(data)
    calc = calculate(spec)
    flats = [p.id for p in spec.panels if p.template == "flat"]
    assert len(flats) == 10
    flat_installed = sum(calc.panels[f].installed_w for f in flats)
    expected = 0.43 * flat_installed + calc.panels["common"].demand_w
    assert round(calc.panels["main"].demand_w, 6) == round(expected, 6)
    assert {calc.panels[f].demand_rule for f in flats} == {"TR-DEM-FLAT"}
    from ampergate.layout.tables import build_tables

    load_schedule = build_tables(spec, calc)[0]
    keys = [n.key for n in load_schedule.notes]
    assert "table.note.demand_unverified" in keys
