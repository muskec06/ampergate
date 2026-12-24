# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Drawing-vs-calculation diff (phase 7 step 04, D-064).

Compares what the drawing states (breaker rated current, cable cross-section, voltage drop) with
what ampergate calculates from the confirmed spec, per element id. A finding of a related rule
on the element adds its rule id, limit and source. Differences only; no verdict on the design.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.drawing.model import TextContent
from ampergate.importer.draft import Stated
from ampergate.layout.tables import TableData, config
from ampergate.report.model import Report

# (stated kind, value key) -> (quantity, unit, related rules)
QUANTITIES: dict[tuple[str, str], tuple[str, str, tuple[str, ...]]] = {
    ("breaker", "rated_a"): ("breaker_a", "A", ("AG-SEL-001", "AG-SEL-002", "AG-SEL-003")),
    ("cable", "mm2"): ("cable_mm2", "mm2", ("AG-SEL-002", "AG-SEL-004", "AG-SEL-005")),
    ("voltage_drop", "pct"): ("vdrop_pct", "%", ("AG-VD-001",)),
}


class DiffRow(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    element: str
    quantity: str
    unit: str
    stated: float
    calculated: float | None
    difference: float | None
    rule_id: str | None = None
    limit: float | None = None
    source: str | None = None
    verified: bool | None = None


def _calculated(calc: CalcResult, element: str, quantity: str) -> float | None:
    sel = calc.selection.items.get(element) if calc.selection is not None else None
    if quantity == "breaker_a":
        return sel.breaker.rated_a if sel is not None and sel.breaker is not None else None
    if quantity == "cable_mm2":
        return sel.cable.mm2 if sel is not None and sel.cable is not None else None
    vd = calc.voltage_drop.items.get(element) if calc.voltage_drop is not None else None
    return vd.drop_pct if vd is not None else None


def audit(stated: list[Stated], calc: CalcResult, report: Report) -> list[DiffRow]:
    rows: list[DiffRow] = []
    for s in stated:
        for key, value in sorted(s.values.items()):
            q = QUANTITIES.get((s.kind, key))
            if q is None or isinstance(value, str):
                continue
            quantity, unit, rules = q
            calc_value = _calculated(calc, s.element, quantity)
            diff = None if calc_value is None else round(value - calc_value, 6)
            finding = next((f for f in report.findings if f.element_id == s.element and f.rule_id in rules), None)
            rows.append(
                DiffRow(
                    element=s.element,
                    quantity=quantity,
                    unit=unit,
                    stated=value,
                    calculated=calc_value,
                    difference=diff,
                    rule_id=finding.rule_id if finding else None,
                    limit=finding.limit if finding else None,
                    source=finding.source if finding else None,
                    verified=finding.verified if finding else None,
                )
            )
    return sorted(rows, key=lambda r: (r.element, r.quantity))


def audit_table(rows: list[DiffRow]) -> TableData:
    cells = [
        {
            "id": r.element,
            "item": TextContent(key=f"audit.{r.quantity}"),
            "unit": r.unit,
            "stated": r.stated,
            "calculated": r.calculated if r.calculated is not None else TextContent(key="audit.not_in_spec"),
            "difference": r.difference,
            "rule": r.rule_id,
            "limit": r.limit,
            "source": r.source,
        }
        for r in rows
    ]
    notes = [TextContent(key="table.note.draft"), TextContent(key="table.note.audit")]
    return TableData(name="audit", definition=config().tables["audit"], rows=cells, notes=notes)
