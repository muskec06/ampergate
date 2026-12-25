# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Texts of several lines, broken by ampergate's own width estimate: the same lines in every format."""

from __future__ import annotations

from ampergate.drawing.model import Text, TextContent
from ampergate.drawing.textwidth import LINE_PITCH, wrap


def single_lines(item: Text, value: str) -> list[Text]:
    """One text item per line; `value` is the item's text in the language of the drawing."""
    if item.lines == 1:
        return [item]
    out: list[Text] = []
    for n, line in enumerate(wrap(value, item.height, item.box_w)):
        y = item.y - n * LINE_PITCH * item.height
        out.append(item.model_copy(update={"lines": 1, "y": y, "content": TextContent(literal=line)}))
    return out
