# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Sheet planning shared by the single-line diagrams (D-103).

A diagram states its least width, the fixed heights of its devices and how many wire links it has
from top to bottom. The smallest sheet that holds it with the legend strip is taken, then links and
columns are stretched so that the diagram fills the area above the strip.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.drawing.model import Item, TextContent
from ampergate.layout.legend import ROW, legend
from ampergate.layout.parts import Canvas, Label, key_label, literal_label
from ampergate.layout.template import block_height, fit_sheet, load_template
from ampergate.spec.model import Spec


class LineGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    margin: float
    frame_inset: float
    strip_gap: float
    link: float
    stretch_y: float
    column_gap: float
    stretch_x: float
    gap: float
    bus_over: float
    text_height: float
    heading_height: float
    note_height: float


@cache
def grid() -> LineGrid:
    text = files("ampergate.layout").joinpath("single_line.yaml").read_text(encoding="utf-8")
    return LineGrid.model_validate(cast(object, yaml.safe_load(text)))


@dataclass(frozen=True)
class Plan:
    width: float
    height: float
    cx: float
    top: float
    """Top of the diagram; it is centred in the area above the strip."""
    link: float
    kx: float
    low: float
    """Lower end of that area."""
    legend: list[Item]


def plan(spec: Spec, body_w: float, fixed_h: float, links: float, names: list[str], notes: list[TextContent]) -> Plan:
    """`links` counts the stretchable wire lengths (each at least grid().link) on the longest path."""
    g = grid()
    tpl = load_template(spec.project.template)
    block = block_height(spec, tpl)
    body_h = fixed_h + links * g.link
    x = g.margin
    best: tuple[float, float, float, float] | None = None
    # More legend rows make the strip higher but narrower; the smallest sheet wins.
    for more in range(3):
        strip = block + more * ROW
        _, legend_w = legend(names, notes, x, g.frame_inset + strip - 3, strip - 5)
        width, height = fit_sheet(
            tpl,
            max(body_w + 2 * g.margin, x + legend_w + 10 + tpl.title_block.width + g.frame_inset),
            body_h + strip + g.frame_inset + g.strip_gap + g.margin,
        )
        if best is None or width * height < best[0]:
            best = (width * height, width, height, strip)
    assert best is not None
    _, width, height, strip = best
    items, _ = legend(names, notes, x, g.frame_inset + strip - 3, strip - 5)
    low = g.frame_inset + strip + g.strip_gap
    free = height - g.margin - low
    link = min(g.stretch_y * g.link, (free - fixed_h) / links)
    kx = min(g.stretch_x, (width - 2 * g.margin) / body_w)
    top = height - g.margin - (free - fixed_h - links * link) / 2
    return Plan(width=width, height=height, cx=width / 2, top=top, link=link, kx=kx, low=low, legend=items)


def centres(widths: list[float], kx: float, cx: float) -> list[float]:
    """Column centres for columns of these widths, scaled by kx and centred on cx."""
    x = cx - sum(widths) * kx / 2
    out: list[float] = []
    for w in widths:
        out.append(x + w * kx / 2)
        x += w * kx
    return out


def bus(canvas: Canvas, ref: str, xs: list[float], y: float, label: Label | None = None) -> None:
    """Busbar over these points, its name above the left end."""
    over = grid().bus_over
    lo, hi = min(xs) - over, max(xs) + over
    canvas.wire(ref, (lo, y), (hi, y), role="bus")
    if label is not None:
        canvas.text(ref, lo, y + 1.6, label)


def under(canvas: Canvas, ref: str, x: float, y: float, labels: list[Label]) -> None:
    """Centred texts below y."""
    for lb in labels:
        y -= 1.4
        canvas.text(ref, x, y, lb, "tc")
        y -= lb.height


def under_height(labels: list[Label]) -> float:
    return sum(lb.height + 1.4 for lb in labels)


def id_note(ref: str) -> Label:
    return literal_label(ref, grid().note_height, "note")


def circuit_kind(kind: str) -> Label:
    return key_label(f"kind.{kind}", grid().heading_height, "heading")
