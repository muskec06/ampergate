# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Panel front view (phase 5 step 04): enclosure outline, one DIN rail per enclosure row, device
blocks sized by modules from the row layout, labelled vertically with element id and rating;
spare blocks; caption with enclosure key; title block. Schematic, not to scale.
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.data.model import DataPack
from ampergate.drawing.model import Drawing, Item, Line, Rect, Sheet, Text, TextContent
from ampergate.drawing.textwidth import box_width
from ampergate.layout.rows import PanelRows, Slot
from ampergate.layout.template import block_height, fit_sheet, load_template, title_block
from ampergate.rules.builtin import spec_hash
from ampergate.spec.model import Spec


class FrontGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    margin: float
    frame_inset: float
    module_w: float
    row_pitch: float
    device_h: float
    pad: float
    label_h: float
    text_height: float
    title_gap: float
    block_gap: float


@cache
def grid() -> FrontGrid:
    text = files("ampergate.layout").joinpath("panel_front.yaml").read_text(encoding="utf-8")
    return FrontGrid.model_validate(cast(object, yaml.safe_load(text)))


def _label(slot: Slot, calc: CalcResult) -> TextContent:
    if slot.kind == "spare":
        return TextContent(key="front.spare")
    if slot.kind == "meter":
        return TextContent(key="front.meter", args={"id": slot.element_id})
    sel = calc.selection.items.get(slot.element_id) if calc.selection is not None else None
    if sel is not None and sel.breaker is not None:
        rating = f"{sel.breaker.series} {sel.breaker.rated_a:g} A"
        return TextContent(key="front.breaker", args={"id": slot.element_id, "rating": rating})
    return TextContent(key="front.breaker_bare", args={"id": slot.element_id, "poles": str(slot.poles or "")})


def layout_panel_front(spec: Spec, calc: CalcResult, pack: DataPack, rows: PanelRows) -> Drawing:
    g = grid()
    tpl = load_template(spec.project.template)
    enc = pack.enclosures[rows.enclosure]
    n_rows = max(enc.rows, len(rows.rows))
    ew = rows.modules_per_row * g.module_w + 2 * g.pad
    eh = n_rows * g.row_pitch + g.pad
    x0 = g.margin + 20
    y0 = g.margin + block_height(spec, tpl) + g.block_gap
    width, height = fit_sheet(
        tpl,
        max(x0 + ew + 20 + g.margin, tpl.title_block.width + 2 * g.margin),
        y0 + eh + g.title_gap + 3 * g.text_height + g.margin,
    )
    items: list[Item] = [Rect(ref=rows.id, role="frame", x=x0, y=y0, w=ew, h=eh)]
    top = y0 + eh - g.pad / 2
    for r in range(n_rows):
        rail_y = top - (r + 0.5) * g.row_pitch
        used = rows.rows[r] if r < len(rows.rows) else []
        # the rail shows only where no device covers it
        rail_from = x0 + g.pad + (used[-1].start + used[-1].modules) * g.module_w if used else x0 + g.pad / 2
        items.append(Line(ref=rows.id, role="wire", x1=x0 + g.pad / 2, y1=rail_y, x2=x0 + g.pad, y2=rail_y))
        if rail_from < x0 + ew - g.pad / 2:
            items.append(Line(ref=rows.id, role="wire", x1=rail_from, y1=rail_y, x2=x0 + ew - g.pad / 2, y2=rail_y))
        for slot in used:
            bx = x0 + g.pad + slot.start * g.module_w
            bw = slot.modules * g.module_w
            by = rail_y - g.device_h / 2
            ref = rows.id if slot.kind == "spare" else slot.element_id
            role = "table" if slot.kind == "spare" else "device"
            items.append(Rect(ref=ref, role=role, x=bx, y=by, w=bw, h=g.device_h))
            content = _label(slot, calc)
            assert content.key is not None
            need = box_width(content.key, g.label_h, **content.args)
            items.append(
                Text(
                    ref=ref,
                    role="label",
                    x=bx + bw / 2,
                    y=by + 1,
                    anchor="bc",
                    height=min(g.label_h, bw - 1),
                    box_w=round(min(need, g.device_h - 2), 2),
                    rotation=90,
                    content=content,
                )
            )
    caption = TextContent(
        key="front.caption",
        args={"enclosure": rows.enclosure, "rows": str(enc.rows), "per_row": str(enc.modules_per_row)},
    )
    assert caption.key is not None
    th = g.text_height
    items.append(
        Text(
            ref=rows.id,
            role="label",
            x=x0,
            y=y0 + eh + g.title_gap,
            height=th,
            box_w=box_width(caption.key, th, **caption.args),
            content=caption,
        )
    )
    fi = g.frame_inset
    items.append(Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi))
    panel = next(p for p in spec.panels if p.id == rows.id)
    name = TextContent(key="drawing.title.panel_front", args={"panel": panel.name})
    filled = {
        "title": name,
        "scale": TextContent(key="tb.scale.none"),
        "sheet": TextContent(key="tb.sheet_of", args={"page": "1", "pages": "1"}),
    }
    items += title_block(spec, tpl, (width - fi, fi), filled, spec_hash(spec)[:12])
    title = {"drawing": name, "project": TextContent(literal=spec.project.name)}
    return Drawing(spec_hash=spec_hash(spec), sheet=Sheet(width=width, height=height, title=title), items=items)
