# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Load a spec file: YAML -> SpecFile -> expanded Spec. Errors are one line each."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import yaml
from pydantic import ValidationError

from ampergate.spec.expand import SpecError, expand
from ampergate.spec.model import Spec, SpecFile

RESERVED_SECTIONS = ("site", "rooms", "compensation", "earthing", "lightning")


def _item(node: object, index: int) -> object:
    items = cast(list[object], node) if isinstance(node, list) else []
    return items[index] if 0 <= index < len(items) else None


def _key(node: object, key: str) -> object:
    mapping = cast(dict[str, object], node) if isinstance(node, dict) else {}
    return mapping.get(key)


def _loc(data: object, loc: tuple[int | str, ...]) -> str:
    """Render a pydantic location, replacing list indexes with element ids where known."""
    out = ""
    node = data
    for part in loc:
        if isinstance(part, int):
            node = _item(node, part)
            cid = _key(node, "id")
            out += f"[{cid if isinstance(cid, str) else part}]"
        else:
            node = _key(node, part)
            out += f".{part}" if out else part
    return out or "spec"


def _format(data: Any, err: ValidationError) -> list[str]:
    lines: list[str] = []
    for e in err.errors():
        # Drop pydantic's union/validator branch markers, keep the data path.
        loc = tuple(p for p in e["loc"] if not (isinstance(p, str) and ("[" in p or p.startswith("function-"))))
        msg = e["msg"].removeprefix("Value error, ")
        lines.append(f"{_loc(data, loc)}: {msg}")
    return lines


def parse_spec(data: Any) -> Spec:
    """Validate already-parsed YAML data and expand it."""
    if not isinstance(data, dict):
        raise SpecError(["spec: top level must be a mapping"])
    mapping = cast(dict[str, Any], data)
    reserved = [f"{k}: section not supported yet" for k in RESERVED_SECTIONS if k in mapping]
    if reserved:
        raise SpecError(reserved)
    try:
        spec_file = SpecFile.model_validate(mapping)
    except ValidationError as err:
        raise SpecError(_format(mapping, err)) from None
    return expand(spec_file)


def load_spec(path: Path) -> Spec:
    """Read a YAML spec file and return the expanded spec; raises SpecError."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as err:
        raise SpecError([f"spec: cannot read {path}: {err.strerror}"]) from None
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as err:
        raise SpecError([f"spec: invalid YAML: {str(err).splitlines()[0]}"]) from None
    return parse_spec(data)
