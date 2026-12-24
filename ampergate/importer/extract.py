# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Imported sheet -> extracted items with values (phase 7 step 02, D-062).

Texts are matched against the regex rules of extract.yaml; block names against block rules,
and block attributes through the attribute tag map. Every item keeps its layer and source
coordinates; items no rule matches are kept as unknown. Nothing here checks the design.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.importer.dxf import ImportedSheet

RULES = Path(__file__).with_name("extract.yaml")


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class TextRule(_M):
    kind: str
    pattern: str
    scale: dict[str, float] = {}


class BlockRule(_M):
    kind: str
    pattern: str


class Group(_M):
    column_mm: float


class Rules(_M):
    texts: list[TextRule]
    blocks: list[BlockRule]
    attributes: dict[str, list[str]]
    group: Group


class Match(_M):
    kind: str
    values: dict[str, float | str]
    span: tuple[int, int] | None = None


class Extracted(_M):
    source: Literal["text", "insert"]
    index: int
    layer: str
    x: float
    y: float
    raw: str
    matches: list[Match]
    attributes: dict[str, str] = {}


class Extraction(_M):
    items: list[Extracted]
    counts: dict[str, int]
    unknown: list[int]
    """Indexes into items of entries no rule matched."""


def load_rules(path: Path = RULES) -> Rules:
    return Rules.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def _value(text: str, factor: float) -> float | str:
    try:
        number = float(text.replace(",", "."))
    except ValueError:
        return text
    return round(number * factor, 6)


def match_text(text: str, rules: Rules) -> list[Match]:
    """All rule matches in one text; a span claimed by an earlier rule is not matched again."""
    out: list[Match] = []
    taken: list[tuple[int, int]] = []
    for rule in rules.texts:
        for m in re.finditer(rule.pattern, text):
            span = m.span()
            if any(span[0] < b and a < span[1] for a, b in taken):
                continue
            values = {k: _value(v, rule.scale.get(k, 1.0)) for k, v in m.groupdict().items() if v is not None}
            taken.append(span)
            out.append(Match(kind=rule.kind, values=values, span=span))
    return sorted(out, key=lambda x: x.span or (0, 0))


def extract(sheet: ImportedSheet, rules: Rules | None = None) -> Extraction:
    r = rules or load_rules()
    tag_map = {tag.upper(): key for key, tags in r.attributes.items() for tag in tags}
    items: list[Extracted] = []
    for t in sheet.texts:
        items.append(
            Extracted(
                source="text", index=len(items), layer=t.layer, x=t.x, y=t.y, raw=t.text, matches=match_text(t.text, r)
            )
        )
    for ins in sheet.inserts:
        matches = [Match(kind=b.kind, values={}) for b in r.blocks if re.search(b.pattern, ins.block)][:1]
        attributes = {tag_map.get(k.upper(), k): v for k, v in sorted(ins.attribs.items())}
        if matches:
            known = {k: _value(v, 1.0) for k, v in attributes.items() if k in r.attributes}
            matches = [Match(kind=matches[0].kind, values=known)]
        items.append(
            Extracted(
                source="insert",
                index=len(items),
                layer=ins.layer,
                x=ins.x,
                y=ins.y,
                raw=ins.block,
                matches=matches,
                attributes=attributes,
            )
        )
    counts: Counter[str] = Counter(m.kind for i in items for m in i.matches)
    unknown = [i.index for i in items if not i.matches]
    counts["unknown"] = len(unknown)
    return Extraction(items=items, counts=dict(sorted(counts.items())), unknown=unknown)
