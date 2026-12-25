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
from ampergate.drawing.model import Column, Drawing, Item, Line, Rect, Role, Sheet, Table, Text, TextContent
from ampergate.drawing.textwidth import box_width, text_width
from ampergate.layout.compensation import layout_compensation
from ampergate.layout.earthing import layout_earthing
from ampergate.layout.generator_sld import layout_generator_sld
from ampergate.layout.lightning import layout_lightning
from ampergate.layout.main_panel import layout_main_panel
from ampergate.layout.panel_front import layout_panel_front, panel_types
from ampergate.layout.plumbing_riser import layout_plumbing_riser
from ampergate.layout.riser import layout_riser
from ampergate.layout.rows import layout_rows
from ampergate.layout.substation_sld import layout_substation_sld
from ampergate.layout.tables import build_tables, layout_results, layout_tables
from ampergate.layout.template import (
    SPEC_FIELDS,
    Template,
    block_height,
    fit_sheet,
    load_template,
    sheet_number_box,
    spec_value,
    title_block,
)
from ampergate.layout.weak_riser import layout_weak_riser
from ampergate.rules.builtin import spec_hash
from ampergate.spec.model import Spec


class SetGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    margin: float
    frame_inset: float
    title_h: float
    sub_h: float
    heading_h: float
    gap: float
    row_height: float
    text_height: float
    col_no: float
    col_title: float
    col_size: float
    col_gap: float
    max_columns: int
    min_rows: int
    data_row: float
    data_label_w: float
    data_value_w: float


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
    results, own = layout_results(spec, build_tables(spec, calc))
    for table in own:
        for n, d in enumerate(layout_tables(spec, table), start=1):
            out.append(SetSheet(key=f"table-{table.name}-{n}", drawing=d))
    out += [SetSheet(key=f"results-{n}", drawing=d) for n, d in enumerate(results, start=1)]
    for key, d in (
        ("compensation", layout_compensation(spec, calc)),
        ("earthing", layout_earthing(spec, calc)),
        ("lightning", layout_lightning(spec, calc)),
    ):
        if d is not None:
            out.append(SetSheet(key=key, drawing=d))
    pack = load_pack(spec.project.data_pack) if spec.project.data_pack is not None else None
    if pack is not None:
        layouts = layout_rows(spec, calc, pack)
        for same in panel_types(spec, calc, layouts):
            drawing = layout_panel_front(spec, calc, pack, layouts[same[0]], same)
            out.append(SetSheet(key=f"panel-{same[0]}", drawing=drawing))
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


def _numbered(tpl: Template, drawing: Drawing, number: str, total: int) -> Drawing:
    items: list[Item] = []
    for it in drawing.items:
        if isinstance(it, Text) and it.content.key == "tb.sheet_of":
            content = TextContent(key="tb.sheet_of", args={"page": number, "pages": str(total)})
            it = it.model_copy(update={"content": content, "box_w": sheet_number_box(tpl, content, it.height)})
        items.append(it)
    return drawing.model_copy(update={"items": items})


def _size(tpl: Template, d: Drawing) -> str:
    """The sheet's format name, or its size in mm when the template has no such format."""
    for s in tpl.sheets:
        if (s.width, s.height) == (d.sheet.width, d.sheet.height):
            return s.name
    return f"{d.sheet.width:g} x {d.sheet.height:g}"


Pair = tuple[TextContent, TextContent]


def _project_data(spec: Spec) -> list[Pair]:
    """Every filled title block field except those the title block itself always shows."""
    out: list[Pair] = []
    for path in SPEC_FIELDS:
        value = spec_value(spec, path)
        if value is not None and path not in ("project.name", "document.drawing_prefix", "document.revision"):
            out.append((TextContent(key=f"tb.{path}"), TextContent(literal=value)))
    return out


def _installation(spec: Spec, calc: CalcResult, total: int) -> list[Pair]:
    root = next(p.id for p in spec.panels if p.parent is None)
    res = calc.panels[root]
    s = spec.supply
    supply = {"phases": s.phases, "voltage": f"{s.voltage_v:g}", "system": s.system}
    out: list[Pair] = [(TextContent(key="set.supply"), TextContent(key="set.supply.value", args=supply))]
    if spec.building is not None:
        out.append((TextContent(key="set.levels"), TextContent(literal=str(len(spec.building.levels)))))
    out.append((TextContent(key="set.panels"), TextContent(literal=str(len(spec.panels)))))
    if spec.circuits:
        out.append((TextContent(key="set.circuits"), TextContent(literal=str(len(spec.circuits)))))
    return [
        *out,
        (TextContent(key="set.installed"), TextContent(key="set.kw", args={"v": f"{res.installed_w / 1000:.2f}"})),
        (TextContent(key="set.demand"), TextContent(key="set.kw", args={"v": f"{res.demand_w / 1000:.2f}"})),
        (TextContent(key="set.current"), TextContent(key="set.a", args={"v": f"{res.current_a:.2f}"})),
        (TextContent(key="set.sheets"), TextContent(literal=str(total))),
    ]


def _cover(spec: Spec, calc: CalcResult, sheets: list[SetSheet], total: int) -> Drawing:
    """Project name on top, the register in balanced columns, project data beside the title block."""
    g = grid()
    tpl = load_template(spec.project.template)
    fi = g.frame_inset
    rows = [
        [
            TextContent(literal=s.number),
            s.drawing.sheet.title.get("drawing", TextContent(literal=s.key)),
            TextContent(literal=_size(tpl, s.drawing)),
        ]
        for s in sheets
    ]
    lists = [("set.project_data", _project_data(spec)), ("set.installation", _installation(spec, calc, total))]
    lists = [(key, pairs) for key, pairs in lists if pairs]
    data_h = g.heading_h + 3 + max(len(pairs) for _, pairs in lists) * g.data_row
    data_w = g.data_label_w + g.data_value_w
    tb_h = block_height(spec, tpl, all_revisions=True)
    strip = max(tb_h, data_h + g.gap)
    table_w = g.col_no + g.col_title + g.col_size
    head_h = g.title_h + g.sub_h + g.heading_h + 3 * g.gap

    def sheet_for(k: int) -> tuple[float, float]:
        per_col = -(-len(rows) // k)
        w = max(k * table_w + (k - 1) * g.col_gap, len(lists) * data_w + tpl.title_block.width)
        h = 2 * g.margin + head_h + (per_col + 1) * g.row_height + g.gap + strip
        return fit_sheet(tpl, w + 2 * g.margin, h)

    # The smallest sheet wins, then the most columns that are not too short.
    counts = [n for n in range(1, g.max_columns + 1) if n == 1 or len(rows) >= n * g.min_rows]
    k = min(counts, key=lambda n: (sheet_for(n)[0] * sheet_for(n)[1], -n))
    width, height = sheet_for(k)
    per_col = -(-len(rows) // k)
    items: list[Item] = []

    def text(role: Role, x: float, y: float, h: float, content: TextContent, room: float) -> None:
        if content.key is not None:
            need = box_width(content.key, h, **content.args)
        else:
            need = round(text_width(content.literal or "", h) + 0.01, 2)
        w = min(need * (1.08 if role == "heading" else 1), room)
        items.append(Text(ref="sheet", role=role, x=x, y=y, anchor="tl", height=h, box_w=round(w, 2), content=content))

    full = width - 2 * g.margin
    y = height - g.margin
    text("heading", g.margin, y, g.title_h, TextContent(literal=spec.project.name), full)
    y -= g.title_h + g.gap / 2
    text("label", g.margin, y, g.sub_h, TextContent(key="set.heading"), full)
    y -= g.sub_h + g.gap / 2
    items.append(Line(ref="sheet", role="frame", x1=g.margin, y1=y, x2=width - g.margin, y2=y))
    y -= g.gap
    text("heading", g.margin, y, g.heading_h, TextContent(key="set.register"), full)
    y -= g.heading_h + g.gap / 2
    # Columns share the full width: the title column takes what is left.
    col_w = (full - (k - 1) * g.col_gap) / k
    title_w = min(col_w - g.col_no - g.col_size, 1.4 * g.col_title)
    cols = [
        Column(width=g.col_no, header=TextContent(key="set.col.no")),
        Column(width=title_w, header=TextContent(key="set.col.title")),
        Column(width=g.col_size, header=TextContent(key="set.col.size")),
    ]
    for i in range(k):
        part = rows[i * per_col : (i + 1) * per_col]
        if part:
            items.append(
                Table(
                    ref="sheet",
                    role="table",
                    x=g.margin + i * (col_w + g.col_gap),
                    y=y,
                    row_height=g.row_height,
                    text_height=g.text_height,
                    columns=cols,
                    rows=part,
                )
            )
    # Project and installation data on the left of the title block.
    room = (width - fi - tpl.title_block.width - g.margin) / len(lists)
    for i, (key, pairs) in enumerate(lists):
        x = g.margin + i * room
        yy = fi + data_h
        text("heading", x, yy, g.heading_h, TextContent(key=key), room)
        yy -= g.heading_h + 3
        for label, value in pairs:
            text("note", x, yy, g.text_height, label, g.data_label_w - 2)
            text("label", x + g.data_label_w, yy, g.text_height, value, room - g.data_label_w - 4)
            yy -= g.data_row
    items.append(Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi))
    title = TextContent(key="drawing.title.cover")
    filled = {
        "title": title,
        "scale": TextContent(key="tb.scale.none"),
        "sheet": TextContent(key="tb.sheet_of", args={"page": "1", "pages": "1"}),
    }
    items += title_block(spec, tpl, (width - fi, fi), filled, spec_hash(spec)[:12], all_revisions=True)
    return Drawing(
        spec_hash=spec_hash(spec),
        sheet=Sheet(
            width=width, height=height, title={"drawing": title, "project": TextContent(literal=spec.project.name)}
        ),
        items=items,
    )


def build_set(spec: Spec, calc: CalcResult) -> list[SetSheet]:
    """Cover first, then the collected sheets; all numbered `<prefix>-NN / total`."""
    prefix = spec.document.drawing_prefix or "E"
    tpl = load_template(spec.project.template)
    body = collect_sheets(spec, calc)
    total = len(body) + 1
    width = max(2, len(str(total)))
    numbers = [f"{prefix}-{i:0{width}d}" for i in range(1, total + 1)]
    body = [s.model_copy(update={"number": numbers[i + 1]}) for i, s in enumerate(body)]
    cover = SetSheet(key="cover", number=numbers[0], drawing=_cover(spec, calc, body, total))
    return [s.model_copy(update={"drawing": _numbered(tpl, s.drawing, s.number, total)}) for s in [cover, *body]]
