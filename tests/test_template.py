# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

from pathlib import Path

import pytest

from ampergate.calc.load import calculate
from ampergate.i18n import LANGUAGES, strings
from ampergate.layout.template import DRAWING_FIELDS, SPEC_FIELDS, fit_sheet, load_template
from ampergate.rules.builtin import run_checks
from ampergate.spec import SpecError
from tests.titleblock_sample import bedas_spec, title_block_text

GOLDEN = Path(__file__).parent / "golden" / "apartment-block.bedas-title-block.json"


def test_title_block_golden() -> None:
    assert title_block_text() == GOLDEN.read_text(encoding="utf-8")


def test_every_field_has_a_label() -> None:
    for lang in LANGUAGES:
        for f in SPEC_FIELDS + DRAWING_FIELDS:
            assert f"tb.{f}" in strings(lang)


def test_bedas_required_fields_are_cited_and_unverified() -> None:
    tpl = load_template("bedas")
    required = [f for f in tpl.fields if f.required]
    assert {f.field for f in required} >= {"project.name", "document.designer.name", "document.date"}
    assert all(f.source and "25305" in f.source and not f.verified for f in required)
    assert tpl.status == "draft"


def test_missing_required_field_is_a_finding() -> None:
    spec = bedas_spec(drop=("drawn_by", "date"))
    rep = run_checks(spec, calculate(spec))
    tpl = [f for f in rep.findings if f.rule_id == "AG-TPL-001"]
    assert [f.element_id for f in tpl] == ["document.date", "document.drawn_by"]
    assert all(f.severity == "warning" and not f.verified and "Md. 11" in f.source for f in tpl)
    full = bedas_spec()
    assert not [f for f in run_checks(full, calculate(full)).findings if f.rule_id == "AG-TPL-001"]


def test_generic_template_requires_nothing() -> None:
    assert not [f for f in load_template("generic").fields if f.required]


def test_fit_sheet() -> None:
    tpl = load_template("generic")
    assert fit_sheet(tpl, 300, 200) == (420, 297)
    assert fit_sheet(tpl, 290, 200) == (297, 210)
    assert fit_sheet(tpl, 2000, 100) == (2000, 100)


def test_unknown_template() -> None:
    from ampergate.spec import parse_spec

    with pytest.raises(SpecError) as info:
        parse_spec(
            {
                "project": {"name": "T", "profile": "none", "power_factor": 1.0, "template": "nope"},
                "supply": {"voltage_v": 400, "phases": 3, "system": "TN-S"},
                "panels": [{"id": "main", "name": "M", "declared_power_w": 1000}],
            }
        )
    assert info.value.lines == ["project.template: no drawing template named nope"]
