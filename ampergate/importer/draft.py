# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Extraction -> draft spec with a source and confidence per value (phase 7 step 03, D-063).

Circuit columns are grouped by x (extract.yaml `group.column_mm`) and given to the nearest panel
block. Power and length go into the spec; stated cable, breaker and voltage drop go into
`stated` for the drawing-vs-calculation diff (they need data pack ids the drawing does not
give). Every value records where it came from: `attribute` (block attribute), `pattern` (text
rule) or `guessed` (a default or a grouping decision). The spec is marked
`import_status: draft`; `check` refuses it until the engineer confirms it.
"""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from ampergate.importer.extract import Extracted, Extraction, Rules, load_rules

Confidence = Literal["attribute", "pattern", "guessed"]
SPEC_KINDS = ("power", "length")
STATED_KINDS = ("breaker", "cable", "voltage_drop")


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SourceEntry(_M):
    path: str
    value: float | str
    confidence: Confidence
    item: int | None = None
    raw: str | None = None


class Stated(_M):
    element: str
    kind: str
    values: dict[str, float | str]
    item: int
    raw: str


class Draft(_M):
    spec: dict[str, Any]
    sources: list[SourceEntry]
    stated: list[Stated]
    unmapped: list[str]

    def counts(self) -> dict[str, int]:
        out = {c: 0 for c in ("attribute", "pattern", "guessed")}
        for s in self.sources:
            out[s.confidence] += 1
        return {**out, "stated": len(self.stated), "unmapped": len(self.unmapped)}


def _slug(text: str, fallback: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug if slug and slug[0].isalpha() else fallback


def _kinds(item: Extracted) -> set[str]:
    return {m.kind for m in item.matches}


def _columns(items: list[Extracted], width: float) -> list[list[Extracted]]:
    cols: list[list[Extracted]] = []
    for item in sorted(items, key=lambda i: (i.x, -i.y, i.index)):
        if cols and item.x - cols[-1][-1].x <= width:
            cols[-1].append(item)
        else:
            cols.append([item])
    return cols


def build_draft(extraction: Extraction, name: str, rules: Rules | None = None) -> Draft:
    r = rules or load_rules()
    sources: list[SourceEntry] = []
    stated: list[Stated] = []
    used: set[int] = set()

    def guess(path: str, value: float | str) -> None:
        sources.append(SourceEntry(path=path, value=value, confidence="guessed"))

    panel_items = sorted((i for i in extraction.items if "panel" in _kinds(i)), key=lambda i: (i.x, -i.y, i.index))
    panels: list[dict[str, Any]] = []
    xs: list[float] = []
    for n, item in enumerate(panel_items, 1):
        used.add(item.index)
        label = item.attributes.get("id") or item.attributes.get("name") or ""
        pid = _slug(label, f"p{n}")
        while pid in {p["id"] for p in panels}:
            pid = f"{pid}-{n}"
        conf: Confidence = "attribute" if label else "guessed"
        sources.append(SourceEntry(path=f"panels/{pid}", value=pid, confidence=conf, item=item.index, raw=item.raw))
        panels.append({"id": pid, "name": item.attributes.get("name") or pid, "circuits": []})
        xs.append(item.x)
    if not panels:
        panels.append({"id": "main", "name": "main", "circuits": []})
        xs.append(0.0)
        guess("panels/main", "main")
    for p in panels[1:]:
        p["parent"] = panels[0]["id"]
        guess(f"panels/{p['id']}/parent", panels[0]["id"])

    candidates = [i for i in extraction.items if _kinds(i) & {*SPEC_KINDS, *STATED_KINDS}]
    counters = [0] * len(panels)
    for col in _columns(candidates, r.group.column_mm):
        kinds = {k for i in col for k in _kinds(i)}
        if not kinds & {"power", "breaker", "cable"}:
            continue
        x = sum(i.x for i in col) / len(col)
        idx = min(range(len(panels)), key=lambda k: (abs(xs[k] - x), k))
        counters[idx] += 1
        pid = panels[idx]["id"]
        cid = f"c{counters[idx]}"
        path = f"panels/{pid}/circuits/{cid}"
        circuit: dict[str, Any] = {"id": cid}
        cores = None
        for item in col:
            used.add(item.index)
            conf = "attribute" if item.source == "insert" else "pattern"
            for m in item.matches:
                if m.kind == "power" and "power_w" not in circuit and "power_w" in m.values:
                    circuit["power_w"] = m.values["power_w"]
                    sources.append(
                        SourceEntry(
                            path=f"{path}/power_w",
                            value=m.values["power_w"],
                            confidence=conf,
                            item=item.index,
                            raw=item.raw,
                        )
                    )
                elif m.kind == "length" and "length_m" not in circuit:
                    circuit["length_m"] = m.values["length_m"]
                    sources.append(
                        SourceEntry(
                            path=f"{path}/length_m",
                            value=m.values["length_m"],
                            confidence=conf,
                            item=item.index,
                            raw=item.raw,
                        )
                    )
                elif m.kind in STATED_KINDS or (m.kind == "breaker" and m.values):
                    if m.kind == "cable":
                        cores = m.values.get("cores")
                    stated.append(
                        Stated(element=f"{pid}-{cid}", kind=m.kind, values=m.values, item=item.index, raw=item.raw)
                    )
        kind = "fixed-load" if "power_w" in circuit else "spare"
        circuit["kind"] = kind
        guess(f"{path}/kind", kind)
        if kind == "fixed-load" and cores in (4.0, 5.0):
            circuit["phase"] = "L123"
            guess(f"{path}/phase", "L123")
        panels[idx]["circuits"].append(circuit)
    for p in panels:
        if not p["circuits"]:
            del p["circuits"]
    spec: dict[str, Any] = {
        "project": {"name": name, "profile": "none", "power_factor": 0.9, "import_status": "draft"},
        "supply": {"voltage_v": 400, "phases": 3, "system": "TN-C-S"},
        "panels": panels,
    }
    for path, value in (
        ("project/power_factor", 0.9),
        ("supply/voltage_v", 400),
        ("supply/phases", 3),
        ("supply/system", "TN-C-S"),
    ):
        guess(path, value)
    unmapped = [f"{i.index}: {i.raw}" for i in extraction.items if i.index not in used]
    return Draft(spec=spec, sources=sources, stated=stated, unmapped=unmapped)
