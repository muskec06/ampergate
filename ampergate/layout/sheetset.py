# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Project sheet set (phase 14 step 01, D-092).

`collect_sheets` gathers every drawing the spec supports in a fixed order with a stable key;
`build_set` puts a cover with the sheet register first and numbers every sheet over the set: the
title block sheet field (key tb.sheet_of) becomes `<prefix>-NN / M`. Drawings are otherwise
unchanged, so each stays byte-identical to its own command's output except for that field.
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.data import load_pack
from ampergate.drawing.model import Column, Drawing, Item, Rect, Sheet, Table, Text, TextContent
from ampergate.drawing.textwidth import box_width
from ampergate.layout.compensation import layout_compensation
from ampergate.layout.earthing import layout_earthing
from ampergate.layout.generator_sld import layout_generator_sld
from ampergate.layout.lightning import layout_lightning
from ampergate.layout.main_panel import layout_main_panel
from ampergate.layout.panel_front import layout_panel_front
from ampergate.layout.plumbing_riser import layout_plumbing_riser
from ampergate.layout.riser import layout_riser
from ampergate.layout.rows import layout_rows
from ampergate.layout.substation_sld import layout_substation_sld
from ampergate.layout.tables import build_tables, layout_tables
from ampergate.layout.template import block_height, fit_sheet, load_template, title_block
from ampergate.layout.weak_riser import layout_weak_riser
from ampergate.rules.builtin import spec_hash
from ampergate.spec.model import Spec


class SetGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    margin: float
    frame_inset: float
    title_h: float
    sub_h: float
    gap: float
    row_height: float
    text_height: float
    col_no: float
    col_title: float
    col_size: float
    block_gap: float


class SetSheet(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    key: str  # stable file stem, e.g. riser, table-load-1, panel-floor1-1
    number: str = ""  # e.g. E-03, set by build_set
    drawing: Drawing


@cache
def grid() -> SetGrid:
    text = files("ampergate.layout").joinpath("sheetset.yaml").read_text(encoding="utf-8")
    return SetGrid.model_validate(cast(object, yaml.safe_load(text)))


def collect_sheets(spec: Spec, calc: CalcResult) -> list[SetSheet]:
    """Every drawing the spec supports, in the set order (D-092)."""
    out: list[SetSheet] = [SetSheet(key="riser", drawing=layout_riser(spec, calc))]
    for table in build_tables(spec, calc):
        for n, d in enumerate(layout_tables(spec, table), start=1):
            out.append(SetSheet(key=f"table-{table.name}-{n}", drawing=d))
    for key, d in (
        ("compensation", layout_compensation(spec, calc)),
        ("earthing", layout_earthing(spec, calc)),
        ("lightning", layout_lightning(spec, calc)),
    ):
        if d is not None:
            out.append(SetSheet(key=key, drawing=d))
    pack = load_pack(spec.project.data_pack) if spec.project.data_pack is not None else None
    if pack is not None:
        for pid, rows in layout_rows(spec, calc, pack).items():
            out.append(SetSheet(key=f"panel-{pid}", drawing=layout_panel_front(spec, calc, pack, rows)))
    for key, d in (
        ("main-panel", layout_main_panel(spec, calc)),
        ("generator-sld", layout_generator_sld(spec, calc)),
        ("substation-sld", layout_substation_sld(spec, calc)),
    ):
        if d is not None:
            out.append(SetSheet(key=key, drawing=d))
    for ws in calc.weak_current:
        d = layout_weak_riser(spec, calc, ws.id)
        if d is not None:
            out.append(SetSheet(key=f"wc-{ws.id}", drawing=d))
    for r in calc.plumbing:
        d = layout_plumbing_riser(spec, calc, r.id)
        if d is not None:
            out.append(SetSheet(key=f"pl-{r.id}", drawing=d))
    return out


def _numbered(drawing: Drawing, number: str, total: int) -> Drawing:
    items: list[Item] = []
    for it in drawing.items:
        if isinstance(it, Text) and it.content.key == "tb.sheet_of":
            content = TextContent(key="tb.sheet_of", args={"page": number, "pages": str(total)})
            it = it.model_copy(
                update={"content": content, "box_w": box_width("tb.sheet_of", it.height, **content.args)}
            )
        items.append(it)
    return drawing.model_copy(update={"items": items})


def _size(d: Drawing) -> str:
    return f"{d.sheet.width:g} x {d.sheet.height:g}"


def _cover(spec: Spec, sheets: list[SetSheet], total: int) -> Drawing:
    g = grid()
    tpl = load_template(spec.project.template)
    cols = [
        Column(width=g.col_no, header=TextContent(key="set.col.no")),
        Column(width=g.col_title, header=TextContent(key="set.col.title")),
        Column(width=g.col_size, header=TextContent(key="set.col.size")),
    ]
    rows = [
        [
            TextContent(literal=s.number),
            s.drawing.sheet.title.get("drawing", TextContent(literal=s.key)),
            TextContent(literal=_size(s.drawing)),
        ]
        for s in sheets
    ]
    table_w = g.col_no + g.col_title + g.col_size
    table_h = (len(rows) + 1) * g.row_height
    content_h = 2 * g.margin + g.title_h + g.sub_h + 2 * g.gap + table_h + g.block_gap + block_height(tpl)
    width, height = fit_sheet(tpl, max(table_w, tpl.title_block.width) + 2 * g.margin, content_h)
    top = height - g.margin
    name = TextContent(literal=spec.project.name)
    sub = TextContent(key="set.subtitle", args={"n": total})
    items: list[Item] = [
        Text(
            ref="sheet",
            role="label",
            x=g.margin,
            y=top,
            anchor="tl",
            height=g.title_h,
            box_w=max(width - 2 * g.margin, 1),
            content=name,
        ),
        Text(
            ref="sheet",
            role="label",
            x=g.margin,
            y=top - g.title_h - g.gap / 2,
            anchor="tl",
            height=g.sub_h,
            box_w=box_width("set.subtitle", g.sub_h, n=total),
            content=sub,
        ),
        Table(
            ref="sheet",
            role="table",
            x=g.margin,
            y=top - g.title_h - g.sub_h - 2 * g.gap,
            row_height=g.row_height,
            text_height=g.text_height,
            columns=cols,
            rows=rows,
        ),
    ]
    fi = g.frame_inset
    items.append(Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi))
    title = TextContent(key="drawing.title.cover")
    filled = {
        "title": title,
        "scale": TextContent(key="tb.scale.none"),
        "sheet": TextContent(key="tb.sheet_of", args={"page": "1", "pages": "1"}),
    }
    items += title_block(spec, tpl, (width - fi, fi), filled, spec_hash(spec)[:12])
    return Drawing(
        spec_hash=spec_hash(spec),
        sheet=Sheet(width=width, height=height, title={"drawing": title, "project": name}),
        items=items,
    )


def build_set(spec: Spec, calc: CalcResult) -> list[SetSheet]:
    """Cover first, then the collected sheets; all numbered `<prefix>-NN / total`."""
    prefix = spec.document.drawing_prefix or "E"
    body = collect_sheets(spec, calc)
    total = len(body) + 1
    width = max(2, len(str(total)))
    numbers = [f"{prefix}-{i:0{width}d}" for i in range(1, total + 1)]
    body = [s.model_copy(update={"number": numbers[i + 1]}) for i, s in enumerate(body)]
    cover = SetSheet(key="cover", number=numbers[0], drawing=_cover(spec, body, total))
    return [s.model_copy(update={"drawing": _numbered(s.drawing, s.number, total)}) for s in [cover, *body]]
