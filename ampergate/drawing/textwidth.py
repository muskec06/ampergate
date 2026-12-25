# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Own text width estimate (no font metrics): sum of per-character class factors x text height.

The factors are ampergate's own rough estimates for a plain sans-serif CAD text style;
they only size reserved boxes. Renderers fit the real text into the box.
"""

from __future__ import annotations

from ampergate.i18n import LANGUAGES, t

NARROW = set("iljIı!|.,:;'`")
WIDE = set("MWmw@%")
FACTORS = {"narrow": 0.3, "space": 0.35, "digit": 0.6, "lower": 0.55, "upper": 0.7, "wide": 0.9, "other": 0.6}


LINE_PITCH = 1.5  # distance between lines of one text, in text heights


def char_class(ch: str) -> str:
    if ch in NARROW:
        return "narrow"
    if ch in WIDE:
        return "wide"
    if ch.isspace():
        return "space"
    if ch.isdigit():
        return "digit"
    if ch.isalpha():
        return "upper" if ch.isupper() else "lower"
    return "other"


def text_width(text: str, height: float) -> float:
    """Estimated width in mm of `text` at `height` mm."""
    return sum(FACTORS[char_class(ch)] for ch in text) * height


def box_width(key: str, height: float, **args: object) -> float:
    """Reserved box width for an i18n key: the widest of all languages, rounded up to 0.01 mm."""
    widest = max(text_width(t(key, lang, **args), height) for lang in LANGUAGES)
    return -(-round(widest * 100, 6) // 1) / 100


def wrap(text: str, height: float, width: float) -> list[str]:
    """Break `text` at spaces so that each line is at most `width` mm wide; a longer word stays whole."""
    out: list[str] = []
    for word in text.split(" "):
        if out and text_width(f"{out[-1]} {word}", height) <= width:
            out[-1] += f" {word}"
        else:
            out.append(word)
    return out


def block_h(lines: int, height: float) -> float:
    """Height of `lines` lines of one text."""
    return (1 + (lines - 1) * LINE_PITCH) * height
