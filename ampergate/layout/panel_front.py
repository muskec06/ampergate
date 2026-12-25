# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Panel front view (phase 5 step 04; faces, device list and type sheets D-104).

Left: the enclosure with one DIN rail per row, devices sized by modules, numbered from the top left
with their rating on the face. Right: the device list by the same numbers and, on a type sheet, the
panels it stands for. Panels with the same enclosure, rows and list form one type; only the phase
may differ. Schematic, not to scale.
"""

from __future__ import annotations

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
    return [phase] if phase is not None else ["L1", "L2", "L3"]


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


def layout_panel_front(
    spec: Spec, calc: CalcResult, pack: DataPack, rows: PanelRows, same: list[str] | None = None
) -> Drawing:
    """The front view of one panel, or of a type when `same` lists several panel ids (this one first)."""
    g = grid()
    h = g.text_height
    same = same or [rows.id]
    names = {p.id: p.name for p in spec.panels}
    enc = pack.enclosures[rows.enclosure]
    n_rows = max(enc.rows, len(rows.rows))
    ew = rows.modules_per_row * g.module_w + 2 * g.pad
    eh = n_rows * g.row_pitch + g.pad

    # Device list; phases of a type are the ones its panels use.
    listed = _list(spec, calc, rows, len(same) > 1)
    slots = [s for row in rows.rows for s in row if s.kind != "spare"]
    lines: list[list[TextContent]] = []
    for n, (slot, line) in enumerate(zip(slots, listed, strict=True), start=1):
        ids = [f"{pid}-{_local(slot.element_id, rows.id)}" if len(same) > 1 else slot.element_id for pid in same]
        phases = sorted({ph for i in ids for ph in _phases(i, spec, calc)})
        cells = {"mark": TextContent(literal=str(n)), "phase": TextContent(literal=", ".join(phases)), **line}
        lines.append([cells[c] for c in g.columns])
    columns = [Column(width=w, header=TextContent(key=f"front.col.{c}")) for c, w in g.columns.items()]
    table_w = sum(g.columns.values())
    head = g.heading_height + 3
    table_h = head + (len(lines) + 1) * g.row_height
    # Panels of the type in as many columns as fit below the list.
    pair_w = table_w / 2
    pair_rows = -(-len(same) // 2) if len(same) > 1 else 0
    list_h = table_h + (g.gap + head + (pair_rows + 1) * g.row_height if pair_rows else 0.0)

    tpl = load_template(spec.project.template)
    strip = block_height(spec, tpl)
    top_h = g.margin + head
    width, height = fit_sheet(
        tpl,
        2 * g.margin + ew + g.gap + table_w,
        max(top_h + eh, g.margin + list_h) + g.strip_gap + strip + g.frame_inset,
    )
    # The front fills what the device list leaves free.
    room_w = width - 2 * g.margin - g.gap - table_w
    room_h = height - top_h - g.strip_gap - strip - g.frame_inset
    k = max(1.0, min(g.stretch, room_w / ew, room_h / eh))
    ew, eh, mw, pitch, dev_h, pad = (v * k for v in (ew, eh, g.module_w, g.row_pitch, g.device_h, g.pad))
    canvas = Canvas()
    items = canvas.items
    x0 = g.margin + (room_w - ew) / 2
    top = height - g.margin

    caption = key_label(
        "front.caption", h, enclosure=rows.enclosure, rows=str(enc.rows), per_row=str(enc.modules_per_row)
    )
    canvas.text(rows.id, x0, top, caption, "tl")
    y0 = height - top_h - eh
    items.append(Rect(ref=rows.id, role="zone", x=x0, y=y0, w=ew, h=eh))
    items.append(Rect(ref=rows.id, role="frame", x=x0, y=y0, w=ew, h=eh))
    number = 0
    for r in range(n_rows):
        rail_y = y0 + eh - pad / 2 - (r + 0.5) * pitch
        used = rows.rows[r] if r < len(rows.rows) else []
        end = used[-1].start + used[-1].modules if used else 0
        for off in (-0.1 * dev_h, 0.1 * dev_h):  # the rail shows where no device covers it
            for a, b in ((x0 + pad / 2, x0 + pad), (x0 + pad + end * mw, x0 + ew - pad / 2)):
                if b - a > 0.01:
                    items.append(Line(ref=rows.id, role="table", x1=a, y1=rail_y + off, x2=b, y2=rail_y + off))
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

    tx = width - g.margin - table_w
    canvas.text(rows.id, tx, top, key_label("front.list", g.heading_height, "heading"), "tl")
    y = top - head
    data = {"ref": rows.id, "role": "table", "x": tx, "row_height": g.row_height, "text_height": h}
    items.append(Table.model_validate({**data, "y": y, "columns": columns, "rows": lines}))
    if pair_rows:
        y -= (len(lines) + 1) * g.row_height + g.gap
        title = key_label("front.panels", g.heading_height, "heading", n=str(len(same)))
        canvas.text(rows.id, tx, y, title, "tl")
        half = [
            Column(width=pair_w * 0.35, header=TextContent(key="table.col.id")),
            Column(width=pair_w * 0.65, header=TextContent(key="table.col.panel")),
        ]
        cells = [[TextContent(literal=pid), TextContent(literal=names[pid])] for pid in same]
        cells += [[TextContent(literal="-")] * 2] * (2 * pair_rows - len(cells))
        both = [cells[i] + cells[i + pair_rows] for i in range(pair_rows)]
        items.append(Table.model_validate({**data, "y": y - head, "columns": half * 2, "rows": both}))

    if len(same) > 1:
        name = TextContent(key="drawing.title.panel_type", args={"panel": names[rows.id], "n": str(len(same) - 1)})
    else:
        name = TextContent(key="drawing.title.panel_front", args={"panel": names[rows.id]})
    return finish(spec, canvas, (width, height), name, g.frame_inset, [])
