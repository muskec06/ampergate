# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Compensation panel single-line diagram: spec + calc -> AGD drawing.

Incoming line from the bank's panel, main breaker, step bus; one column per capacitor step
(breaker, contactor, capacitor, kvar label) and the reactive power relay on the left. Grid values
from compensation.yaml; title block from the drawing template (D-045).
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


class CompGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    margin: float
    frame_inset: float
    incoming_top: float
    breaker_offset: float
    bus_offset: float
    step_gap: float
    relay_gap: float
    fuse_offset: float
    contactor_offset: float
    capacitor_offset: float
    label_offsets: list[float]
    label_x: float
    text_height: float


@cache
def grid() -> CompGrid:
    text = files("ampergate.layout").joinpath("compensation.yaml").read_text(encoding="utf-8")
    return CompGrid.model_validate(cast(object, yaml.safe_load(text)))


def layout_compensation(spec: Spec, calc: CalcResult) -> Drawing | None:
    """The compensation panel diagram, or None when the spec has no compensation."""
    comp = calc.compensation
    if comp is None:
        return None
    g = grid()
    h = g.text_height
    pid = comp.panel
    steps = comp.steps_var
    tpl = load_template(spec.project.template)
    x_relay = g.margin + 10
    x_in = x_relay + g.relay_gap
    xs = [x_in + i * g.step_gap for i in range(len(steps))] or [x_in]
    content_w = xs[-1] + g.step_gap + g.margin
    width, height = fit_sheet(
        tpl,
        max(content_w, tpl.title_block.width + 2 * g.margin),
        g.margin + g.label_offsets[-1] + 3 * h + block_height(spec, tpl) + 2 * g.margin,
    )

    def y(offset: float) -> float:
        return height - g.margin - offset

    items: list[Item] = []

    def text(x: float, yy: float, content: TextContent) -> None:
        assert content.key is not None
        bw = box_width(content.key, h, **content.args)
        items.append(Text(ref=pid, role="label", x=x, y=yy, height=h, box_w=bw, content=content))

    def sym(name: str, x: float, offset: float) -> None:
        items.append(SymbolRef(ref=pid, role="device", name=name, x=x, y=y(offset)))

    def wire(x1: float, o1: float, x2: float, o2: float) -> None:
        items.append(Line(ref=pid, role="wire", x1=x1, y1=y(o1), x2=x2, y2=y(o2)))

    text(x_in + g.label_x, y(g.incoming_top - 4), TextContent(key="comp.incoming", args={"panel": pid}))
    wire(x_in, g.incoming_top, x_in, g.breaker_offset - 10)
    sym("breaker", x_in, g.breaker_offset)
    wire(x_in, g.breaker_offset, x_in, g.bus_offset)
    wire(min(x_relay, xs[0]), g.bus_offset, max(xs[-1], x_in), g.bus_offset)
    # relay hangs from the bus on the left
    wire(x_relay, g.bus_offset, x_relay, g.fuse_offset)
    sym("relay", x_relay, g.fuse_offset + 10)
    text(x_relay - 8, y(g.fuse_offset + 10 + 5), TextContent(key="comp.relay"))
    for i, (x, q) in enumerate(zip(xs, steps, strict=False), start=1):
        wire(x, g.bus_offset, x, g.fuse_offset - 10)
        sym("breaker", x, g.fuse_offset)
        wire(x, g.fuse_offset, x, g.contactor_offset - 10)
        sym("contactor", x, g.contactor_offset)
        wire(x, g.contactor_offset, x, g.capacitor_offset - 10)
        sym("capacitor", x, g.capacitor_offset)
        text(x - 6, y(g.label_offsets[0]), TextContent(key="comp.step", args={"n": str(i)}))
        text(x - 6, y(g.label_offsets[1]), TextContent(key="comp.kvar", args={"kvar": f"{q / 1000:g}"}))
    if not steps:
        text(x_in + g.label_x, y(g.fuse_offset), TextContent(key="comp.no_steps"))
    total = TextContent(
        key="comp.total",
        args={"kvar": f"{comp.bank_var / 1000:g}", "pf": f"{comp.power_factor_after:.2f}"},
    )
    text(g.margin, y(g.label_offsets[-1] + 2 * h + 2), total)
    fi = g.frame_inset
    items.append(Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi))
    filled = {
        "title": TextContent(key="drawing.title.compensation"),
        "scale": TextContent(key="tb.scale.none"),
        "sheet": TextContent(key="tb.sheet_of", args={"page": "1", "pages": "1"}),
    }
    items += title_block(spec, tpl, (width - fi, fi), filled, spec_hash(spec)[:12])
    title = {
        "drawing": TextContent(key="drawing.title.compensation"),
        "project": TextContent(literal=spec.project.name),
    }
    return Drawing(
        spec_hash=spec_hash(spec),
        sheet=Sheet(width=width, height=height, title=title),
        symbols=symbols("breaker", "contactor", "capacitor", "relay"),
        items=items,
    )
