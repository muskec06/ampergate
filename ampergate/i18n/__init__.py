# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""User-visible strings in `en` (default) and `tr`: `t(key, lang, **args)`."""

from __future__ import annotations

import string
from functools import cache
from importlib.resources import files
from typing import Literal, cast

import yaml

LANGUAGES: tuple[Literal["en", "tr"], ...] = ("en", "tr")


class I18nError(KeyError):
    """A key or a placeholder argument is missing."""


@cache
def strings(lang: str) -> dict[str, str]:
    """All strings of one language (flat key -> template)."""
    if lang not in LANGUAGES:
        raise I18nError(f"unknown language '{lang}'")
    text = files("ampergate.i18n").joinpath(f"{lang}.yaml").read_text(encoding="utf-8")
    data = cast(dict[str, object], yaml.safe_load(text))
    out: dict[str, str] = {}
    for key, value in data.items():
        if not isinstance(value, str):
            raise I18nError(f"{lang}.yaml: value of '{key}' must be a string")
        out[key] = value
    return out


def placeholders(template: str) -> set[str]:
    """Names of `{name}` placeholders in a template."""
    return {name for _, name, _, _ in string.Formatter().parse(template) if name}


def t(key: str, lang: str = "en", /, **args: object) -> str:
    """Translate `key` into `lang`, filling `{name}` placeholders from `args`; missing key raises."""
    table = strings(lang)
    if key not in table:
        raise I18nError(f"missing i18n key '{key}' in {lang}")
    try:
        return table[key].format(**args)
    except KeyError as err:
        raise I18nError(f"i18n key '{key}' needs argument {err}") from None
