# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from ampergate.cli import app
from ampergate.i18n import LANGUAGES, strings
from ampergate.i18n.errors import Msg
from ampergate.spec import SpecError, parse_spec

ROOT = Path(__file__).parent.parent
CODE_KEY = re.compile(r'(?:fail\(|msg\([^,]+, )"([a-z0-9_]+)"')


def bad_spec() -> dict[str, Any]:
    return {
        "project": {"name": "B", "profile": "none", "power_factor": 1.5},
        "supply": {"voltage_v": 230, "phases": 1, "system": "TN-X"},
        "panels": [{"id": "main", "name": "M", "circuits": [{"id": "a", "kind": "socket", "power_w": 1, "count": 2}]}],
    }


def test_error_codes_in_code_have_keys() -> None:
    codes = {m for p in (ROOT / "ampergate").rglob("*.py") for m in CODE_KEY.findall(p.read_text(encoding="utf-8"))}
    assert len(codes) > 30
    for lang in LANGUAGES:
        missing = sorted(c for c in codes if f"err.{c}" not in strings(lang))
        assert missing == [], (lang, missing)


def test_spec_errors_render_in_both_languages() -> None:
    with pytest.raises(SpecError) as info:
        parse_spec(bad_spec())
    en, tr = info.value.render("en"), info.value.render("tr")
    assert en == info.value.lines
    assert "project.power_factor: Input should be less than or equal to 1.0" in en
    assert "project.power_factor: 1.0 veya daha küçük olmalı" in tr
    assert "supply.system: Değer şunlardan biri olmalı: 'TN-C', 'TN-S', 'TN-C-S', 'TT', 'IT'" in tr
    assert "panels[main].circuits[a]: power_w veya count x unit_power_w verin, ikisini birden değil" in tr


def test_tree_and_pack_errors_in_turkish() -> None:
    d = bad_spec()
    d["project"] = {"name": "B", "profile": "none", "power_factor": 1.0, "data_pack": "missing"}
    d["supply"]["system"] = "TN-S"
    d["panels"][0]["circuits"] = [{"id": "a", "kind": "socket", "power_w": 1}]
    with pytest.raises(SpecError) as info:
        parse_spec(d)
    assert info.value.render("tr") == ["project.data_pack: pack missing: bulunamadı (bilinenler: illustrative)"]
    d["project"].pop("data_pack")
    d["panels"].append({"id": "sub", "name": "S", "parent": "nope"})
    with pytest.raises(SpecError) as info:
        parse_spec(d)
    assert "panels[sub].parent: bilinmeyen pano 'nope'" in info.value.render("tr")


def test_unknown_pydantic_type_falls_back_to_english() -> None:
    m = Msg("x", "some_new_pydantic_type", {}, "Some English text")
    assert m.render("tr") == "x: Some English text"


@pytest.mark.parametrize(("lang", "language", "text"), [(None, "tr", "Alan gerekli"), ("en", "tr", "Field required")])
def test_cli_uses_spec_language(tmp_path: Path, lang: str | None, language: str, text: str) -> None:
    spec = tmp_path / "s.yaml"
    spec.write_text(f"project: {{name: B, language: {language}, profile: none}}\nsupply: {{}}\npanels: []\n", "utf-8")
    args = ["validate", str(spec), *(["--lang", lang] if lang else [])]
    res = CliRunner().invoke(app, args)
    assert res.exit_code == 2
    assert f"project.power_factor: {text}" in res.output
