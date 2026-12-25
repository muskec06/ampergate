# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Panel front view (phase 5 step 04; faces, device list and type sheets D-104).

Left: the enclosure with one DIN rail per row, devices sized by modules, numbered from the top left
with their rating on the face. Right: the device list by the same numbers and, on a type sheet, the
panels it stands for. Panels with the same enclosure, rows and list form one type; only the phase
may differ. Schematic, not to scale.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.data.model import DataPack
from ampergate.drawing.model import Circle, Column, Drawing, Line, Rect, Table, TextContent
from ampergate.layout.parts import Canvas, finish, key_label, literal_label
from ampergate.layout.rows import PanelRows, Slot
from ampergate.layout.template import block_height, fit_sheet, load_template
from ampergate.spec.model import Spec


class FrontGrid(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    margin: float
    frame_inset: float
    strip_gap: float
    module_w: float
    row_pitch: float
    device_h: float
    pad: float
    stretch: float
    gap: float
    columns: dict[str, float]
    row_height: float
    text_height: float
    heading_height: float
    note_height: float


@cache
def grid() -> FrontGrid:
    text = files("ampergate.layout").joinpath("panel_front.yaml").read_text(encoding="utf-8")
    return FrontGrid.model_validate(cast(object, yaml.safe_load(text)))


def _local(element_id: str, panel_id: str) -> str:
    """A circuit id without its panel's prefix; feeder ids stay whole."""
    return element_id.removeprefix(f"{panel_id}-")


def _device(slot: Slot, calc: CalcResult) -> TextContent:
    if slot.kind == "meter":
        return TextContent(key="front.kwh")
    sel = calc.selection.items.get(slot.element_id) if calc.selection is not None else None
    if sel is not None and sel.breaker is not None:
        return TextContent(literal=f"{sel.breaker.series} {sel.breaker.rated_a:g} A")
    return TextContent(literal="-")


def _phases(element_id: str, spec: Spec, calc: CalcResult) -> list[str]:
    """The phase of a single-phase device, all three of a three-phase one, none of a spare circuit."""
    circuit = next((c for c in spec.circuits if c.id == element_id), None)
    if circuit is not None and circuit.kind == "spare":
        return ["-"]
    phase = calc.circuits[element_id].phase if circuit is not None else calc.panels[element_id].phase
    return [phase] if phase in ("L1", "L2", "L3") else ["L1", "L2", "L3"]


def _list(spec: Spec, calc: CalcResult, rows: PanelRows, short: bool) -> list[dict[str, TextContent]]:
    """The device list without numbers and phases, spare places left out."""
    names = {p.id: TextContent(literal=p.name) for p in spec.panels}
    names |= {c.id: TextContent(key=f"kind.{c.kind}") for c in spec.circuits}
    out: list[dict[str, TextContent]] = []
    for slot in (s for row in rows.rows for s in row if s.kind != "spare"):
        eid = slot.element_id
        sel = calc.selection.items.get(eid) if calc.selection is not None else None
        cable = f"{sel.cable.type} {sel.cable.mm2:g} mm²" if sel is not None and sel.cable is not None else "-"
        out.append(
            {
                "id": TextContent(literal=_local(eid, rows.id) if short else eid),
                "description": names[eid],
                "breaker": _device(slot, calc),
                "poles": TextContent(literal=str(slot.poles or "-")),
                "cable": TextContent(literal="-" if slot.kind == "meter" else cable),
            }
        )
    return out


def panel_types(spec: Spec, calc: CalcResult, layouts: dict[str, PanelRows]) -> list[list[str]]:
    """Panel ids grouped by equal front view and device list, in spec order."""
    groups: dict[str, list[str]] = {}
    for pid, rows in layouts.items():
        slots = [[(s.kind, s.start, s.modules) for s in row] for row in rows.rows]
        listed = [{k: v.model_dump_json() for k, v in line.items()} for line in _list(spec, calc, rows, True)]
        groups.setdefault(repr((rows.enclosure, slots, listed)), []).append(pid)
    return list(groups.values())


@dataclass(frozen=True)
class _Block:
    """One panel or type: its front and its lists, with the sizes at stretch 1."""

    rows: PanelRows
    same: list[str]
    n_rows: int
    front_w: float
    front_h: float
    lines: list[list[TextContent]]
    list_h: float


def _block(spec: Spec, calc: CalcResult, pack: DataPack, rows: PanelRows, same: list[str]) -> _Block:
    g = grid()
    listed = _list(spec, calc, rows, len(same) > 1)
    slots = [s for row in rows.rows for s in row if s.kind != "spare"]
    lines: list[list[TextContent]] = []
    for n, (slot, line) in enumerate(zip(slots, listed, strict=True), start=1):
        # Phases of a type are the ones its panels use.
        ids = [f"{pid}-{_local(slot.element_id, rows.id)}" if len(same) > 1 else slot.element_id for pid in same]
        phases = sorted({ph for i in ids for ph in _phases(i, spec, calc)})
        cells = {"mark": TextContent(literal=str(n)), "phase": TextContent(literal=", ".join(phases)), **line}
        lines.append([cells[c] for c in g.columns])
    list_h = _head() + (len(lines) + 1) * g.row_height
    if len(same) > 1:
        list_h += g.gap + _head() + (-(-len(same) // 2) + 1) * g.row_height
    n_rows = max(pack.enclosures[rows.enclosure].rows, len(rows.rows))
    front_w = rows.modules_per_row * g.module_w + 2 * g.pad
    return _Block(rows, same, n_rows, front_w, n_rows * g.row_pitch + g.pad, lines, list_h)


def _head() -> float:
    return grid().heading_height + 3


def _table_w() -> float:
    return sum(grid().columns.values())


def _caption_h() -> float:
    """Panel name and enclosure above the front."""
    return _head() + grid().text_height + 2.5


def _draw_front(
    canvas: Canvas, spec: Spec, calc: CalcResult, pack: DataPack, b: _Block, x0: float, top: float, k: float
) -> None:
    g = grid()
    rows, items, h = b.rows, canvas.items, g.text_height
    names = {p.id: p.name for p in spec.panels}
    enc = pack.enclosures[rows.enclosure]
    ew, eh, mw, pitch, dev_h, pad = (v * k for v in (b.front_w, b.front_h, g.module_w, g.row_pitch, g.device_h, g.pad))
    canvas.text(rows.id, x0, top, literal_label(names[rows.id], g.heading_height, "heading"), "tl")
    caption = key_label(
        "front.caption", h, enclosure=rows.enclosure, rows=str(enc.rows), per_row=str(enc.modules_per_row)
    )
    canvas.text(rows.id, x0, top - _head(), caption, "tl")
    y0 = top - _caption_h() - eh
    items.append(Rect(ref=rows.id, role="zone", x=x0, y=y0, w=ew, h=eh))
    items.append(Rect(ref=rows.id, role="frame", x=x0, y=y0, w=ew, h=eh))
    number = 0
    for r in range(b.n_rows):
        rail_y = y0 + eh - pad / 2 - (r + 0.5) * pitch
        used = rows.rows[r] if r < len(rows.rows) else []
        end = used[-1].start + used[-1].modules if used else 0
        for off in (-0.1 * dev_h, 0.1 * dev_h):  # the rail shows where no device covers it
            for x1, x2 in ((x0 + pad / 2, x0 + pad), (x0 + pad + end * mw, x0 + ew - pad / 2)):
                if x2 - x1 > 0.01:
                    items.append(Line(ref=rows.id, role="table", x1=x1, y1=rail_y + off, x2=x2, y2=rail_y + off))
        for slot in used:
            x, w, y = x0 + pad + slot.start * mw, slot.modules * mw, rail_y - dev_h / 2
            cx = x + w / 2
            if slot.kind == "spare":
                items.append(Rect(ref=rows.id, role="table", x=x, y=y, w=w, h=dev_h))
                canvas.text(rows.id, cx, rail_y, key_label("front.spare", g.note_height, "note"), "mc")
                continue
            ref = slot.element_id
            number += 1
            items.append(Rect(ref=ref, role="device", x=x, y=y, w=w, h=dev_h))
            canvas.text(ref, cx, y + dev_h + 1.2, literal_label(str(number), h, "heading"), "bc")
            if slot.kind == "meter":
                sw, sh = min(w * 0.6, 22.0), dev_h * 0.22
                items.append(Rect(ref=ref, role="table", x=cx - sw / 2, y=y + dev_h * 0.62, w=sw, h=sh))
                canvas.text(ref, cx, y + dev_h * 0.62 + sh / 2, literal_label("kWh", g.note_height), "mc")
                items.append(Circle(ref=ref, role="table", cx=cx, cy=y + dev_h * 0.3, r=dev_h * 0.07))
                continue
            # Toggle in the middle, one line per module, rating below it.
            for m in range(1, slot.modules):
                items.append(Line(ref=ref, role="table", x1=x + m * mw, y1=y, x2=x + m * mw, y2=y + dev_h))
            tw = max(mw * 0.4, w - mw * 0.6)
            items.append(Rect(ref=ref, role="table", x=cx - tw / 2, y=rail_y - dev_h * 0.1, w=tw, h=dev_h * 0.2))
            sel = calc.selection.items.get(ref) if calc.selection is not None else None
            if sel is not None and sel.breaker is not None:
                rating = literal_label(f"{sel.breaker.rated_a:g} A", g.note_height)
                if slot.modules == 1:
                    canvas.text(ref, cx, y + dev_h * 0.2, rating, "mc")
                else:
                    canvas.text(ref, x + mw / 2, y + dev_h * 0.2, rating, "mc")


def _draw_lists(canvas: Canvas, spec: Spec, b: _Block, x: float, top: float) -> None:
    """The device list and, for a type, the panels it stands for."""
    g = grid()
    ref = b.rows.id
    names = {p.id: p.name for p in spec.panels}
    canvas.text(ref, x, top, key_label("front.list", g.heading_height, "heading"), "tl")
    y = top - _head()
    data = {"ref": ref, "role": "table", "x": x, "row_height": g.row_height, "text_height": g.text_height}
    columns = [Column(width=w, header=TextContent(key=f"front.col.{c}")) for c, w in g.columns.items()]
    canvas.items.append(Table.model_validate({**data, "y": y, "columns": columns, "rows": b.lines}))
    if len(b.same) == 1:
        return
    y -= (len(b.lines) + 1) * g.row_height + g.gap
    canvas.text(ref, x, y, key_label("front.panels", g.heading_height, "heading", n=str(len(b.same))), "tl")
    pair_w = _table_w() / 2
    half = [
        Column(width=pair_w * 0.35, header=TextContent(key="table.col.id")),
        Column(width=pair_w * 0.65, header=TextContent(key="table.col.panel")),
    ]
    n = -(-len(b.same) // 2)
    cells = [[TextContent(literal=pid), TextContent(literal=names[pid])] for pid in b.same]
    cells += [[TextContent(literal="-")] * 2] * (2 * n - len(cells))
    both = [cells[i] + cells[i + n] for i in range(n)]
    canvas.items.append(Table.model_validate({**data, "y": y - _head(), "columns": half * 2, "rows": both}))


def _size(spec: Spec, blocks: list[_Block]) -> tuple[float, float]:
    g = grid()
    tpl = load_template(spec.project.template)
    body = sum(max(_caption_h() + b.front_h, b.list_h) for b in blocks) + g.gap * (len(blocks) - 1)
    return fit_sheet(
        tpl,
        2 * g.margin + max(b.front_w for b in blocks) + g.gap + _table_w(),
        g.margin + body + g.strip_gap + block_height(spec, tpl) + g.frame_inset,
    )


def panel_groups(spec: Spec, calc: CalcResult, pack: DataPack, layouts: dict[str, PanelRows]) -> list[list[list[str]]]:
    """Panel types per sheet of the set: a type joins the sheet before it when the sheet stays the
    same size. A panel without devices has no front to show and gets none."""
    out: list[list[list[str]]] = []
    blocks: list[_Block] = []
    for same in panel_types(spec, calc, layouts):
        rows = layouts[same[0]]
        if not any(rows.rows):
            continue
        b = _block(spec, calc, pack, rows, same)
        if blocks and _size(spec, [*blocks, b]) == _size(spec, blocks):
            blocks.append(b)
            out[-1].append(same)
        else:
            blocks = [b]
            out.append([same])
    return out


def layout_panels(
    spec: Spec, calc: CalcResult, pack: DataPack, layouts: dict[str, PanelRows], groups: list[list[str]]
) -> Drawing:
    """Front views and device lists of one or more panels or types, below each other."""
    g = grid()
    blocks = [_block(spec, calc, pack, layouts[same[0]], same) for same in groups]
    width, height = _size(spec, blocks)
    strip = block_height(spec, load_template(spec.project.template)) + g.strip_gap + g.frame_inset
    room_w = width - 2 * g.margin - g.gap - _table_w()
    room_h = height - g.margin - strip - g.gap * (len(blocks) - 1)
    # The fronts fill what the lists leave free, all at the same scale.
    wide, high = max(b.front_w for b in blocks), sum(b.front_h for b in blocks)
    k = max(1.0, min(g.stretch, room_w / wide, (room_h - _caption_h() * len(blocks)) / high))
    if sum(max(_caption_h() + b.front_h * k, b.list_h) for b in blocks) > room_h:
        k = 1.0
    canvas = Canvas()
    top = height - g.margin
    for b in blocks:
        _draw_front(canvas, spec, calc, pack, b, g.margin + (room_w - wide * k) / 2, top, k)
        _draw_lists(canvas, spec, b, width - g.margin - _table_w(), top)
        top -= max(_caption_h() + b.front_h * k, b.list_h) + g.gap
    names = {p.id: p.name for p in spec.panels}
    first = names[groups[0][0]]
    if len(groups) > 1:
        name = TextContent(key="drawing.title.panel_fronts", args={"panels": ", ".join(names[s[0]] for s in groups)})
    elif len(groups[0]) > 1:
        name = TextContent(key="drawing.title.panel_type", args={"panel": first, "n": str(len(groups[0]) - 1)})
    else:
        name = TextContent(key="drawing.title.panel_front", args={"panel": first})
    return finish(spec, canvas, (width, height), name, g.frame_inset, [])


def layout_panel_front(spec: Spec, calc: CalcResult, pack: DataPack, rows: PanelRows) -> Drawing:
    """The front view of one panel."""
    return layout_panels(spec, calc, pack, {rows.id: rows}, [[rows.id]])
