# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Load a spec file: YAML -> SpecFile -> expanded Spec. Errors are one line each."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import yaml
from pydantic import ValidationError

from ampergate.data import DataPackError, load_pack
from ampergate.rules.profile import ProfileError, apply_profile, load_profile
from ampergate.spec.expand import SpecError, expand
from ampergate.spec.model import BreakerSpec, CableSpec, Spec, SpecFile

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
    spec = expand(spec_file)
    try:
        spec = apply_profile(spec, load_profile(spec.project.profile))
    except ProfileError as err:
        raise SpecError([f"project.profile: {line}" for line in err.lines]) from None
    if spec.project.data_pack is not None:
        check_pack(spec, spec.project.data_pack)
    return spec


def check_pack(spec: Spec, name: str) -> None:
    """The data pack loads and every key the spec uses (installation, cable, breaker) exists in it."""
    try:
        pack = load_pack(name)
    except DataPackError as err:
        raise SpecError([f"project.data_pack: {line}" for line in err.lines]) from None
    errors: list[str] = []

    def installation(where: str, key: str | None) -> None:
        if key is not None and key not in pack.installation_methods:
            errors.append(f"{where}.installation: '{key}' not in pack {name}")

    def cable(where: str, c: CableSpec | None) -> None:
        if c is None:
            return
        ct = pack.cable_types.get(c.type)
        if ct is None:
            errors.append(f"{where}.cable.type: '{c.type}' not in pack {name}")
        elif c.mm2 not in [s.mm2 for s in ct.sizes]:
            errors.append(f"{where}.cable.mm2: {c.mm2:g} not in cable type {c.type}")

    def breaker(where: str, b: BreakerSpec | None) -> None:
        if b is None:
            return
        bs = pack.breaker_series.get(b.series)
        if bs is None:
            errors.append(f"{where}.breaker.series: '{b.series}' not in pack {name}")
        elif b.rated_a not in bs.rated_a:
            errors.append(f"{where}.breaker.rated_a: {b.rated_a:g} not in series {b.series}")

    d = spec.project.defaults
    if d is not None:
        for key in (d.cable_type_1ph, d.cable_type_3ph):
            if key not in pack.cable_types:
                errors.append(f"project.defaults: cable type '{key}' not in pack {name}")
        for key in d.breaker_series:
            if key not in pack.breaker_series:
                errors.append(f"project.defaults: breaker series '{key}' not in pack {name}")
        installation("project.defaults", d.installation)
    for p in spec.panels:
        if p.feeder is not None:
            where = f"panels[{p.id}].feeder"
            installation(where, p.feeder.installation)
            cable(where, p.feeder.cable)
            breaker(where, p.feeder.breaker)
        for c in p.circuits:
            where = f"circuits[{c.id}]"
            installation(where, c.installation)
            cable(where, c.cable)
            breaker(where, c.breaker)
    if errors:
        raise SpecError(errors)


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
