# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""MV/LV substation single-line diagram (phase 12 step 03, D-086).

Top to bottom: MV busbar (ref: substation id) with the MV cells hanging below in spec order (ref:
cell id; designer label inside, kind, id and rating below it); from the transformer cell a wire to
the transformer, drawn as two overlapping circles (ref: transformer id) with ratings and loading
beside it; then the LV main incoming device (ref: root panel), the LV busbar (ref: root panel) and
one box per outgoing feeder of the root panel (ref: child panel or root circuit id) with its breaker
and cable. Not to scale; sizes from substation_sld.yaml.
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.drawing.model import Anchor, Circle, Drawing, Item, Line, Rect, Sheet, Text, TextContent
from ampergate.drawing.textwidth import box_width
from ampergate.layout.template import block_height, fit_sheet, load_template, title_block
from ampergate.rules.builtin import spec_hash
from ampergate.spec.model import Spec


class SubGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    cell_w: float
    cell_h: float
    cell_gap: float
    drop: float
    tr_r: float
    tr_overlap: float
    level_gap: float
    main_w: float
    main_h: float
    feeder_w: float
    feeder_h: float
    feeder_gap: float
    pad: float
    margin: float
    frame_inset: float
    text_height: float
    label_h: float
    title_gap: float
    block_gap: float


@cache
def grid() -> SubGrid:
    text = files("ampergate.layout").joinpath("substation_sld.yaml").read_text(encoding="utf-8")
    return SubGrid.model_validate(cast(object, yaml.safe_load(text)))


def _text(ref: str, x: float, y: float, h: float, content: TextContent, anchor: Anchor = "mc") -> Text:
    assert content.key is not None
    return Text(
        ref=ref,
        role="label",
        x=x,
        y=y,
        anchor=anchor,
        height=h,
        box_w=box_width(content.key, h, **content.args),
        content=content,
    )


def _boxed(ref: str, x: float, y: float, w: float, h: float, lh: float, lines: list[TextContent]) -> list[Item]:
    """A device box with one or two centred label lines."""
    out: list[Item] = [Rect(ref=ref, role="device", x=x, y=y, w=w, h=h)]
    step = lh * 1.8
    first = y + h / 2 + step * (len(lines) - 1) / 2
    out += [_text(ref, x + w / 2, first - i * step, lh, c) for i, c in enumerate(lines)]
    return out


def _width(minimum: float, pad: float, h: float, lines: list[TextContent]) -> float:
    need = max(box_width(c.key or "", h, **c.args) for c in lines) + pad
    return max(minimum, -(-round(need * 100, 6) // 1) / 100)


def _num(v: float | None, fmt: str = "g") -> str:
    return "-" if v is None else format(v, fmt)


def layout_substation_sld(spec: Spec, calc: CalcResult) -> Drawing | None:
    sub, tr = spec.substation, calc.transformer
    if sub is None or tr is None:
        return None
    g = grid()
    lh, th = g.label_h, g.text_height
    root = tr.root
    # MV cells: labels and widths
    cells: list[tuple[str, float, list[TextContent]]] = []
    for c in sub.mv_cells:
        lines = [
            TextContent(key="sub.cell.label", args={"label": c.label}),
            TextContent(key=f"sub.cell.{c.kind}", args={"id": c.id})
            if c.rated_a is None
            else TextContent(key=f"sub.cell.{c.kind}.rated", args={"id": c.id, "a": f"{c.rated_a:g}"}),
        ]
        cells.append((c.id, _width(g.cell_w, g.pad, lh, lines), lines))
    cells_w = sum(w for _, w, _ in cells) + g.cell_gap * (len(cells) - 1)
    # outgoing feeders
    sel = calc.selection.items if calc.selection is not None else {}
    outs = [p.id for p in spec.panels if p.parent == root] + [c.id for c in spec.circuits if c.panel_id == root]
    feeders: list[tuple[str, float, list[TextContent]]] = []
    for fid in outs:
        s = sel.get(fid)
        brk = s.breaker if s is not None else None
        cab = s.cable if s is not None else None
        lines = [
            TextContent(key="sub.feeder.id", args={"id": fid}),
            TextContent(
                key="sub.feeder.data",
                args={"a": _num(brk.rated_a if brk else None), "mm2": _num(cab.mm2 if cab else None)},
            ),
        ]
        feeders.append((fid, _width(g.feeder_w, g.pad, lh, lines), lines))
    feeders_w = sum(w for _, w, _ in feeders) + g.feeder_gap * max(len(feeders) - 1, 0)
    tr_lines = [
        TextContent(
            key="sub.tr.rating",
            args={"id": tr.id, "kva": f"{tr.sn_kva:g}", "group": tr.vector_group or "-", "uk": f"{tr.uk_pct:g}"},
        ),
        TextContent(key="sub.tr.voltage", args={"kv": f"{tr.primary_kv:g}", "v": f"{spec.supply.voltage_v:g}"}),
        TextContent(key="sub.tr.loading", args={"kva": f"{tr.demand_kva:.1f}", "pct": f"{tr.loading_pct:.1f}"}),
    ]
    tr_text_w = max(box_width(c.key or "", lh, **c.args) for c in tr_lines)
    main_lines = [
        TextContent(key="sub.lv_main", args={"id": root}),
        TextContent(
            key="sub.lv_main.device", args={"device": tr.incoming_device or "-", "a": _num(tr.incoming_rated_a)}
        ),
    ]
    main_w = _width(g.main_w, g.pad, lh, main_lines)
    bus_label_w = 40.0
    body_w = max(cells_w, feeders_w, 2 * (2 * g.tr_r + tr_text_w + 6), main_w) + bus_label_w
    tr_h = 4 * g.tr_r - g.tr_overlap
    body_h = g.drop + g.cell_h + g.level_gap + tr_h + g.level_gap + g.main_h + g.level_gap
    body_h += g.drop + g.feeder_h
    tpl = load_template(spec.project.template)
    x0 = g.margin + 10
    y0 = g.margin + block_height(spec, tpl) + g.block_gap
    width, height = fit_sheet(
        tpl,
        max(x0 + body_w + g.margin + 10, tpl.title_block.width + 2 * g.margin),
        y0 + body_h + g.title_gap + 3 * th + g.margin,
    )
    items: list[Item] = []
    bx = x0 + bus_label_w  # left end of the busbars
    span = body_w - bus_label_w
    cx = bx + span / 2
    top = y0 + body_h
    # MV busbar and cells
    y_mv = top
    items.append(Line(ref=sub.id, role="wire", x1=bx, y1=y_mv, x2=bx + span, y2=y_mv))
    items.append(
        _text(sub.id, x0, y_mv, lh, TextContent(key="sub.mv_bus", args={"kv": f"{tr.primary_kv:g}"}), anchor="ml")
    )
    yc = y_mv - g.drop - g.cell_h
    x = cx - cells_w / 2
    tr_x = cx
    for (cid, w, lines), cell in zip(cells, sub.mv_cells, strict=True):
        items.append(Line(ref=cid, role="wire", x1=x + w / 2, y1=y_mv, x2=x + w / 2, y2=yc + g.cell_h))
        items += _boxed(cid, x, yc, w, g.cell_h, lh, lines)
        if cell.kind == "transformer":
            tr_x = x + w / 2
        x += w + g.cell_gap
    # transformer: two overlapping circles under the transformer cell
    y_tr_top = yc - g.level_gap
    c1 = y_tr_top - g.tr_r
    c2 = c1 - 2 * g.tr_r + g.tr_overlap
    items += [
        Line(ref=tr.id, role="wire", x1=tr_x, y1=yc, x2=tr_x, y2=y_tr_top),
        Circle(ref=tr.id, role="device", cx=tr_x, cy=c1, r=g.tr_r),
        Circle(ref=tr.id, role="device", cx=tr_x, cy=c2, r=g.tr_r),
    ]
    ty = (c1 + c2) / 2 + lh * 1.8
    items += [_text(tr.id, tr_x + g.tr_r + 6, ty - i * lh * 1.8, lh, c, anchor="ml") for i, c in enumerate(tr_lines)]
    # LV main device
    y_tr_bot = c2 - g.tr_r
    ym = y_tr_bot - g.level_gap - g.main_h
    items.append(Line(ref=root, role="wire", x1=tr_x, y1=y_tr_bot, x2=tr_x, y2=ym + g.main_h))
    items += _boxed(root, tr_x - main_w / 2, ym, main_w, g.main_h, lh, main_lines)
    # LV busbar and feeders
    y_lv = ym - g.level_gap
    items.append(Line(ref=root, role="wire", x1=tr_x, y1=ym, x2=tr_x, y2=y_lv))
    items.append(Line(ref=root, role="wire", x1=bx, y1=y_lv, x2=bx + span, y2=y_lv))
    items.append(
        _text(root, x0, y_lv, lh, TextContent(key="sub.lv_bus", args={"v": f"{spec.supply.voltage_v:g}"}), anchor="ml")
    )
    yf = y_lv - g.drop - g.feeder_h
    x = cx - feeders_w / 2
    for fid, w, lines in feeders:
        items.append(Line(ref=fid, role="wire", x1=x + w / 2, y1=y_lv, x2=x + w / 2, y2=yf + g.feeder_h))
        items += _boxed(fid, x, yf, w, g.feeder_h, lh, lines)
        x += w + g.feeder_gap
    caption = TextContent(key="sub.caption", args={"id": sub.id})
    items.append(_text(sub.id, x0, top + g.title_gap, th, caption, anchor="bl"))
    fi = g.frame_inset
    items.append(Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi))
    name = TextContent(key="drawing.title.substation_sld", args={"name": sub.name})
    filled = {
        "title": name,
        "scale": TextContent(key="tb.scale.none"),
        "sheet": TextContent(key="tb.sheet_of", args={"page": "1", "pages": "1"}),
    }
    items += title_block(spec, tpl, (width - fi, fi), filled, spec_hash(spec)[:12])
    title = {"drawing": name, "project": TextContent(literal=spec.project.name)}
    return Drawing(spec_hash=spec_hash(spec), sheet=Sheet(width=width, height=height, title=title), items=items)
