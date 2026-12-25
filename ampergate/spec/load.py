# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Load a spec file: YAML -> SpecFile -> expanded Spec. Errors are one line each."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import yaml
from pydantic import ValidationError

from ampergate.data import DataPackError, load_pack
from ampergate.i18n.errors import AgError, Msg, from_validation, msg
from ampergate.layout.template import load_template
from ampergate.rules.profile import ProfileError, apply_profile, load_profile
from ampergate.spec.expand import SpecError, expand
from ampergate.spec.model import BreakerSpec, CableSpec, Spec, SpecFile

RESERVED_SECTIONS: tuple[str, ...] = ()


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


def parse_spec(data: Any) -> Spec:
    """Validate already-parsed YAML data and expand it."""
    if not isinstance(data, dict):
        raise SpecError([msg("spec", "spec_not_mapping")])
    mapping = cast(dict[str, Any], data)
    reserved = [msg(k, "spec_reserved") for k in RESERVED_SECTIONS if k in mapping]
    if reserved:
        raise SpecError(reserved)
    try:
        spec_file = SpecFile.model_validate(mapping)
    except ValidationError as err:
        raise SpecError(from_validation(err, lambda loc: _loc(mapping, loc))) from None
    spec = expand(spec_file)
    try:
        spec = apply_profile(spec, load_profile(spec.project.profile))
    except ProfileError as err:
        raise SpecError([m.under("project.profile") for m in err.msgs]) from None
    try:
        load_template(spec.project.template)
    except AgError as err:
        raise SpecError(err.msgs) from None
    unknown = [
        msg(
            f"panels[{p.id}].demand_method",
            "spec_unknown_demand_method",
            method=p.demand_method,
            profile=spec.project.profile,
        )
        for p in spec.panels
        if p.demand_method is not None and p.demand_method not in spec.demand_methods
    ]
    if unknown:
        raise SpecError(unknown)
    if spec.project.data_pack is not None:
        check_pack(spec, spec.project.data_pack)
    return spec


def check_pack(spec: Spec, name: str) -> None:
    """The data pack loads and every key the spec uses (installation, cable, breaker) exists in it."""
    try:
        pack = load_pack(name)
    except DataPackError as err:
        raise SpecError([m.under("project.data_pack") for m in err.msgs]) from None
    errors: list[Msg] = []

    def installation(where: str, key: str | None) -> None:
        if key is not None and key not in pack.installation_methods:
            errors.append(msg(f"{where}.installation", "pack_no_key", key=key, pack=name))

    def cable(where: str, c: CableSpec | None) -> None:
        if c is None:
            return
        ct = pack.cable_types.get(c.type)
        if ct is None:
            errors.append(msg(f"{where}.cable.type", "pack_no_key", key=c.type, pack=name))
        elif c.mm2 not in [s.mm2 for s in ct.sizes]:
            errors.append(msg(f"{where}.cable.mm2", "pack_no_size", mm2=f"{c.mm2:g}", type=c.type))

    def breaker(where: str, b: BreakerSpec | None) -> None:
        if b is None:
            return
        bs = pack.breaker_series.get(b.series)
        if bs is None:
            errors.append(msg(f"{where}.breaker.series", "pack_no_key", key=b.series, pack=name))
        elif b.rated_a not in bs.rated_a:
            errors.append(msg(f"{where}.breaker.rated_a", "pack_no_rating", rated=f"{b.rated_a:g}", series=b.series))

    for p in spec.panels:
        if p.enclosure is not None and p.enclosure not in pack.enclosures:
            errors.append(msg(f"panels[{p.id}].enclosure", "pack_no_key", key=p.enclosure, pack=name))
    for r in spec.rooms:
        if r.luminaire not in pack.luminaire_types:
            errors.append(msg(f"rooms[{r.id}].luminaire", "pack_no_key", key=r.luminaire, pack=name))
    comp = spec.compensation
    if comp is not None and comp.step_series is not None and comp.step_series not in pack.capacitor_series:
        errors.append(msg("compensation.step_series", "pack_no_key", key=comp.step_series, pack=name))
    d = spec.project.defaults
    if d is not None:
        for key in (d.cable_type_1ph, d.cable_type_3ph):
            if key not in pack.cable_types:
                errors.append(msg("project.defaults", "pack_default_cable", key=key, pack=name))
        for key in d.breaker_series:
            if key not in pack.breaker_series:
                errors.append(msg("project.defaults", "pack_default_breaker", key=key, pack=name))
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
    for r in spec.plumbing:
        where = f"plumbing.risers[{r.id}]"
        if pack.plumbing is None:
            errors.append(msg(where, "pack_no_plumbing", pack=name))
            continue
        for kind in sorted({k for counts in r.fixtures.values() for k in counts}):
            if kind not in pack.plumbing.fixture_types:
                errors.append(msg(f"{where}.fixtures", "pack_no_key", key=kind, pack=name))
    if errors:
        raise SpecError(errors)


def load_spec(path: Path) -> Spec:
    """Read a YAML spec file and return the expanded spec; raises SpecError."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as err:
        raise SpecError([msg("spec", "spec_cannot_read", path=path, reason=err.strerror)]) from None
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as err:
        raise SpecError([msg("spec", "spec_invalid_yaml", detail=str(err).splitlines()[0])]) from None
    return parse_spec(data)
