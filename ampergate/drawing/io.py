# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Read and write AGD files (`*.agd.json`): sorted keys, 0.01 mm rounding, fixed item order."""

from __future__ import annotations

import json
from functools import cache
from importlib.resources import files
from pathlib import Path
from typing import cast

import yaml
from pydantic import TypeAdapter

from ampergate.drawing.model import ROLE_ORDER, Drawing, Item, SymbolDef

_SYMBOLS = TypeAdapter(dict[str, SymbolDef])


@cache
def symbol_library() -> dict[str, SymbolDef]:
    """The built-in symbol set (ampergate/drawing/symbols.yaml)."""
    text = files("ampergate.drawing").joinpath("symbols.yaml").read_text(encoding="utf-8")
    return _SYMBOLS.validate_python(cast(object, yaml.safe_load(text)))


def symbols(*names: str) -> dict[str, SymbolDef]:
    """Definitions of the named library symbols, for a drawing's symbol table."""
    lib = symbol_library()
    return {n: lib[n] for n in sorted(set(names))}


def _anchor(item: Item) -> tuple[float, float]:
    data = item.model_dump()
    for kx, ky in (("x", "y"), ("x1", "y1"), ("cx", "cy")):
        if kx in data:
            return float(data[kx]), float(data[ky])
    points = cast(list[tuple[float, float]], data.get("points", [(0.0, 0.0)]))
    return points[0]


def item_key(item: Item) -> tuple[int, str, float, float, str, str]:
    """Order: role, ref, position (x, y), type, then the item's JSON as a final tie-break."""
    x, y = _anchor(item)
    return ROLE_ORDER.index(item.role), item.ref, x, y, item.type, item.model_dump_json()


def normalize(drawing: Drawing) -> Drawing:
    """The drawing with items in the fixed order."""
    return drawing.model_copy(update={"items": sorted(drawing.items, key=item_key)})


def dump_agd(drawing: Drawing) -> str:
    data = normalize(drawing).model_dump(mode="json")
    return json.dumps(data, sort_keys=True, indent=1, ensure_ascii=False) + "\n"


def parse_agd(text: str) -> Drawing:
    return normalize(Drawing.model_validate_json(text))


def write_agd(drawing: Drawing, path: Path) -> None:
    path.write_text(dump_agd(drawing), encoding="utf-8")


def read_agd(path: Path) -> Drawing:
    return parse_agd(path.read_text(encoding="utf-8"))
