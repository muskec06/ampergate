# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Earthing scheme: main earthing terminal, earthing conductor, one column per electrode with
its id, type and calculated resistance. Grid from earthing.yaml; title block from the template.
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.drawing.io import symbols
from ampergate.drawing.model import Drawing, Item, Line, Rect, Sheet, SymbolRef, Text, TextContent
from ampergate.drawing.textwidth import box_width
from ampergate.layout.template import block_height, fit_sheet, load_template, title_block
from ampergate.rules.builtin import spec_hash
from ampergate.spec.model import Spec


class EarthGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    margin: float
    frame_inset: float
    terminal_offset: float
    bus_offset: float
    electrode_gap: float
    electrode_offset: float
    label_offsets: list[float]
    label_x: float
    text_height: float


@cache
def grid() -> EarthGrid:
    text = files("ampergate.layout").joinpath("earthing.yaml").read_text(encoding="utf-8")
    return EarthGrid.model_validate(cast(object, yaml.safe_load(text)))


def layout_earthing(spec: Spec, calc: CalcResult) -> Drawing | None:
    """The earthing scheme, or None when the spec has no electrodes."""
    er = calc.earthing
    if er is None:
        return None
    g = grid()
    h = g.text_height
    tpl = load_template(spec.project.template)
    ids = [e.id for e in spec.earthing.electrodes]
    x0 = g.margin + 30
    xs = [x0 + i * g.electrode_gap for i in range(len(ids))]
    width, height = fit_sheet(
        tpl,
        max(xs[-1] + g.electrode_gap + g.margin, tpl.title_block.width + 2 * g.margin),
        g.margin + g.label_offsets[-1] + 4 * h + block_height(spec, tpl) + 2 * g.margin,
    )

    def y(offset: float) -> float:
        return height - g.margin - offset

    items: list[Item] = []

    def text(ref: str, x: float, yy: float, content: TextContent) -> None:
        assert content.key is not None
        bw = box_width(content.key, h, **content.args)
        items.append(Text(ref=ref, role="label", x=x, y=yy, height=h, box_w=bw, content=content))

    x_met = x0
    items.append(SymbolRef(ref="sheet", role="device", name="terminal", x=x_met, y=y(g.terminal_offset)))
    text("sheet", x_met + 17, y(g.terminal_offset - 1), TextContent(key="earth.met"))
    items.append(Line(ref="sheet", role="wire", x1=x_met, y1=y(g.terminal_offset), x2=x_met, y2=y(g.bus_offset)))
    items.append(Line(ref="sheet", role="wire", x1=xs[0], y1=y(g.bus_offset), x2=xs[-1], y2=y(g.bus_offset)))
    for x, eid in zip(xs, ids, strict=True):
        res = er.electrodes[eid]
        items.append(Line(ref=eid, role="wire", x1=x, y1=y(g.bus_offset), x2=x, y2=y(g.electrode_offset)))
        items.append(SymbolRef(ref=eid, role="device", name="earth", x=x, y=y(g.electrode_offset)))
        r = res.resistance_ohm
        value = TextContent(key="earth.r", args={"r": f"{r:.2f}"}) if r is not None else TextContent(key="earth.r_none")
        text(eid, x + g.label_x, y(g.label_offsets[0]), TextContent(key="earth.id", args={"id": eid}))
        text(eid, x + g.label_x, y(g.label_offsets[1]), TextContent(key=f"earth.type.{res.type}"))
        text(eid, x + g.label_x, y(g.label_offsets[2]), value)
    if er.lower_bound_ohm is not None and er.best_single_ohm is not None:
        bounds = TextContent(
            key="earth.bounds", args={"low": f"{er.lower_bound_ohm:.2f}", "high": f"{er.best_single_ohm:.2f}"}
        )
        text("sheet", g.margin, y(g.label_offsets[-1] + 2 * h + 2), bounds)
    fi = g.frame_inset
    items.append(Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi))
    filled = {
        "title": TextContent(key="drawing.title.earthing"),
        "scale": TextContent(key="tb.scale.none"),
        "sheet": TextContent(key="tb.sheet_of", args={"page": "1", "pages": "1"}),
    }
    items += title_block(spec, tpl, (width - fi, fi), filled, spec_hash(spec)[:12])
    title = {
        "drawing": TextContent(key="drawing.title.earthing"),
        "project": TextContent(literal=spec.project.name),
    }
    return Drawing(
        spec_hash=spec_hash(spec),
        sheet=Sheet(width=width, height=height, title=title),
        symbols=symbols("terminal", "earth"),
        items=items,
    )
