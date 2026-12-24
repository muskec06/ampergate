# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Bill of materials and label list (phase 5 step 05), as table data.

BOM lines: breakers by series, rating and poles (from the selection; without one, by poles
only), meters by kind, cables by type and cross-section with summed lengths (circuits and
feeders that have both a cable and a length), enclosures by key. Label list: one line per
device in row-layout order. No prices or supplier codes (out of scope).
"""

from __future__ import annotations

from collections import Counter, defaultdict

from ampergate.calc.load import CalcResult
from ampergate.data.model import DataPack
from ampergate.drawing.model import TextContent
from ampergate.layout.rows import layout_rows
from ampergate.layout.tables import Cell, TableData, config
from ampergate.spec.model import Spec

PCS = TextContent(key="bom.unit.pcs")
METRE = TextContent(key="bom.unit.m")


def build_bom(spec: Spec, calc: CalcResult, pack: DataPack | None) -> list[TableData]:
    if calc.modules is None or pack is None:
        return []
    sel = calc.selection.items if calc.selection is not None else {}
    breakers: Counter[tuple[str, float, int]] = Counter()
    meters: Counter[str] = Counter()
    for pm in calc.modules.panels.values():
        for d in pm.devices:
            if d.kind == "meter":
                meter_kind = next(
                    p.feeder.meter.kind
                    for p in spec.panels
                    if p.id == d.element_id and p.feeder is not None and p.feeder.meter is not None
                )
                meters[meter_kind] += 1
                continue
            choice = sel[d.element_id].breaker if d.element_id in sel else None
            series, rated = (choice.series, choice.rated_a) if choice is not None else ("-", 0.0)
            breakers[(series, rated, d.poles or 1)] += 1
    cables: dict[tuple[str, float], float] = defaultdict(float)
    lengths = {c.id: c.length_m for c in spec.circuits} | {
        p.id: p.feeder.length_m for p in spec.panels if p.feeder is not None
    }
    missing = 0
    for eid, item in sel.items():
        length = lengths.get(eid)
        if item.cable is None or length is None:
            missing += 1
            continue
        cables[(item.cable.type, item.cable.mm2)] += length
    enclosures = Counter(pm.enclosure for pm in calc.modules.panels.values() if pm.enclosure is not None)
    rows: list[dict[str, Cell]] = []
    for (series, rated, poles), n in sorted(breakers.items()):
        desc = (
            TextContent(key="bom.breaker", args={"series": series, "rated": f"{rated:g}", "poles": str(poles)})
            if series != "-"
            else TextContent(key="bom.breaker_open", args={"poles": str(poles)})
        )
        rows.append({"item": TextContent(key="bom.item.breaker"), "description": desc, "unit": PCS, "quantity": n})
    for kind, n in sorted(meters.items()):
        rows.append(
            {
                "item": TextContent(key="bom.item.meter"),
                "description": TextContent(key=f"bom.meter.{kind}"),
                "unit": PCS,
                "quantity": n,
            }
        )
    for (ctype, mm2), length in sorted(cables.items()):
        desc = TextContent(key="bom.cable", args={"type": ctype, "mm2": f"{mm2:g}"})
        rows.append({"item": TextContent(key="bom.item.cable"), "description": desc, "unit": METRE, "quantity": length})
    for key, n in sorted(enclosures.items()):
        desc = TextContent(literal=f"{key} ({pack.enclosures[key].description})")
        rows.append({"item": TextContent(key="bom.item.enclosure"), "description": desc, "unit": PCS, "quantity": n})
    notes = [TextContent(key="table.note.draft"), TextContent(key="table.note.bom", args={"pack": pack.header.name})]
    if missing:
        notes.append(TextContent(key="table.note.bom_missing_cable", args={"count": str(missing)}))
    cfg = config()
    tables = [TableData(name="bom", definition=cfg.tables["bom"], rows=rows, notes=notes)]
    kinds = {c.id: c.kind for c in spec.circuits}
    names = {p.id: p.name for p in spec.panels}
    labels: list[dict[str, Cell]] = []
    for pid, pr in layout_rows(spec, calc, pack).items():
        for r, row in enumerate(pr.rows, start=1):
            for slot in row:
                if slot.kind == "spare":
                    continue
                if slot.kind == "meter":
                    text: Cell = TextContent(key="label.meter", args={"panel": names[slot.element_id]})
                elif slot.element_id in kinds:
                    text = TextContent(key=f"kind.{kinds[slot.element_id]}")
                else:
                    text = TextContent(literal=names[slot.element_id])
                choice = sel[slot.element_id].breaker if slot.element_id in sel and slot.kind == "breaker" else None
                labels.append(
                    {
                        "panel": pid,
                        "row": r,
                        "id": slot.element_id,
                        "text": text,
                        "rating": f"{choice.series} {choice.rated_a:g} A" if choice is not None else None,
                    }
                )
    tables.append(
        TableData(
            name="labels",
            definition=cfg.tables["labels"],
            rows=labels,
            notes=[TextContent(key="table.note.draft"), TextContent(key="table.note.labels")],
        )
    )
    return tables
