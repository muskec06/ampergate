# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

from pathlib import Path

import pytest

from ampergate.calc.load import calculate
from ampergate.drawing.model import Text, TextContent
from ampergate.i18n import LANGUAGES, strings
from ampergate.layout.sheetset import SetSheet, build_set
from ampergate.layout.template import (
    DRAWING_FIELDS,
    REVISIONS_SHOWN,
    SPEC_FIELDS,
    block_height,
    fit_sheet,
    load_template,
    title_block,
)
from ampergate.rules.builtin import run_checks
from ampergate.spec import SpecError
from ampergate.spec.model import Revision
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


def test_revision_table_in_the_block_and_on_the_cover() -> None:
    spec = bedas_spec()
    revisions = [Revision(rev=str(i), date="2026-12-25", text=f"change {i}") for i in range(6)]
    spec = spec.model_copy(update={"document": spec.document.model_copy(update={"revisions": revisions})})
    tpl = load_template("bedas")
    assert block_height(spec, tpl, all_revisions=True) - block_height(spec, tpl) == 2 * tpl.title_block.rev_h
    cover, riser = build_set(spec, calculate(spec))[:2]

    def listed(sheet: SetSheet) -> list[str]:
        texts = [i.content.literal or "" for i in sheet.drawing.items if isinstance(i, Text)]
        return [t for t in texts if t.startswith("change")]

    assert listed(cover) == [f"change {i}" for i in range(5, -1, -1)]
    assert listed(riser) == [f"change {i}" for i in range(5, 5 - REVISIONS_SHOWN, -1)]
    current = [i.content.args for i in riser.drawing.items if isinstance(i, Text) and i.content.key == "tb.rev"]
    assert current == [{"no": "5"}]


def test_title_block_texts_stay_in_the_block_and_apart() -> None:
    long = "A very long project or drawing name that would never fit the cell at its full text height, not even nearly"
    for name in ("generic", "bedas"):
        spec = bedas_spec(drop=("stage",))
        spec = spec.model_copy(update={"project": spec.project.model_copy(update={"name": long})})
        tpl = load_template(name)
        filled = {k: TextContent(literal=long) for k in ("title", "scale", "sheet")}
        items = title_block(spec, tpl, (400, 5), filled, "0" * 12)
        boxes = [(i.x, i.y, i.x + i.box_w, i.y + i.height) for i in items if isinstance(i, Text)]
        top = 5 + block_height(spec, tpl)
        assert all(b[0] >= 400 - tpl.title_block.width and b[1] >= 5 and b[2] <= 400 and b[3] <= top for b in boxes)
        for n, a in enumerate(boxes):
            for b in boxes[n + 1 :]:
                assert a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1], (a, b)


@pytest.mark.parametrize(
    ("document", "word"),
    [
        ({"revisions": [{"rev": "0", "date": "d", "text": "a"}, {"rev": "0", "date": "d", "text": "b"}]}, "unique"),
        ({"revision": "1", "revisions": [{"rev": "0", "date": "d", "text": "a"}]}, "last line of revisions (0)"),
    ],
)
def test_revision_errors(document: dict[str, object], word: str) -> None:
    from ampergate.spec import parse_spec

    with pytest.raises(SpecError) as info:
        parse_spec(
            {
                "project": {"name": "T", "profile": "none", "power_factor": 1.0},
                "supply": {"voltage_v": 400, "phases": 3, "system": "TN-S"},
                "document": document,
                "panels": [{"id": "main", "name": "M", "declared_power_w": 1000}],
            }
        )
    assert any(word in line for line in info.value.lines)
