# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

import pytest

from ampergate.calc.load import NOTE_NO_DEMAND_FACTOR
from ampergate.i18n import LANGUAGES, I18nError, placeholders, strings, t
from ampergate.report.model import SEVERITY_ORDER


def test_same_keys_and_placeholders() -> None:
    en, tr = strings("en"), strings("tr")
    assert set(en) == set(tr), set(en) ^ set(tr)
    for key in en:
        assert placeholders(en[key]) == placeholders(tr[key]), key


@pytest.mark.parametrize("lang", LANGUAGES)
def test_keys_used_in_code_exist(lang: str) -> None:
    keys = [f"severity.{s}" for s in SEVERITY_ORDER]
    keys += ["rule.AG-SPEC-001", "rule.AG-BAL-001", "skip.no-limit", f"calc.note.{NOTE_NO_DEMAND_FACTOR}"]
    for key in keys:
        assert key in strings(lang)


def test_translate() -> None:
    assert t("cli.wrote", "en", path="x") == "wrote x"
    assert t("summary.unverified", "tr") == "(doğrulanmadı)"


def test_missing_key_and_argument() -> None:
    with pytest.raises(I18nError, match="missing i18n key"):
        t("nope.key", "en")
    with pytest.raises(I18nError, match="needs argument"):
        t("cli.wrote", "en")
    with pytest.raises(I18nError, match="unknown language"):
        t("cli.wrote", "de", path="x")


def test_rule_texts_use_only_finding_line_arguments() -> None:
    """report/write.finding_line passes element, value and unit; the limit is printed separately."""
    from ampergate.i18n import placeholders, strings

    for lang in ("en", "tr"):
        for key, text in strings(lang).items():
            if key.startswith("rule."):
                assert placeholders(text) <= {"element", "value", "unit"}, (lang, key)
