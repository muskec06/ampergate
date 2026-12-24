# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Find and patch spec elements by their stable id (phase 6 step 01, D-057).

Works on the parsed YAML data (before expansion). Element ids resolve to a path:
panels/<id>, panels/<panel>/circuits/<local id> (global id "<panel>-<local id>"), rooms/<id>,
earthing/electrodes/<id>, panel_templates/<name>, and the singletons "lightning", "compensation", "site", "project",
"supply", "document". Ids that come from a template instance cannot be patched one by one; the
error names the template. Patches are checked with `parse_spec` before anything is written.
"""

from __future__ import annotations

import copy
from typing import Any, Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.i18n.errors import AgError, msg
from ampergate.spec.load import parse_spec
from ampergate.spec.model import Spec

SINGLETONS = ("lightning", "compensation", "site", "project", "supply", "document")


class EditError(AgError):
    """An element id or field that cannot be resolved or patched."""


class Edit(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    op: Literal["set", "remove"]
    element: str
    field: str | None = None
    value: Any = None


def _items(node: object) -> list[dict[str, Any]]:
    if not isinstance(node, list):
        return []
    return [cast(dict[str, Any], x) for x in cast(list[Any], node) if isinstance(x, dict)]


def locate(data: Any, element: str) -> list[str | int]:
    """Path (keys and list indexes) of an element in the raw spec data."""
    root = cast(dict[str, Any], data) if isinstance(data, dict) else {}
    if element in SINGLETONS and element in root:
        return [element]
    for i, p in enumerate(_items(root.get("panels"))):
        pid = p.get("id")
        if pid == element:
            return ["panels", i]
        for j, c in enumerate(_items(p.get("circuits"))):
            if f"{pid}-{c.get('id')}" == element:
                return ["panels", i, "circuits", j]
        tpl = p.get("template")
        if tpl is not None and isinstance(pid, str) and element.startswith(f"{pid}-"):
            raise EditError([msg(element, "edit_from_template", template=str(tpl), entry=pid)])
    templates = root.get("panel_templates")
    if isinstance(templates, dict) and element in templates:
        return ["panel_templates", element]
    for i, r in enumerate(_items(root.get("rooms"))):
        if r.get("id") == element:
            return ["rooms", i]
    earthing = root.get("earthing")
    if isinstance(earthing, dict):
        for i, e in enumerate(_items(cast(dict[str, Any], earthing).get("electrodes"))):
            if e.get("id") == element:
                return ["earthing", "electrodes", i]
    raise EditError([msg(element, "edit_unknown_element")])


def get(data: Any, path: list[str | int]) -> Any:
    node = data
    for seg in path:
        node = node[seg]
    return node


def apply_edits(data: Any, edits: list[Edit]) -> tuple[Any, Spec]:
    """A patched copy of `data` and its parsed spec; raises EditError or SpecError."""
    out = copy.deepcopy(data)
    for e in edits:
        path = locate(out, e.element)
        if e.op == "remove":
            if len(path) < 2:
                raise EditError([msg(e.element, "edit_cannot_remove")])
            parent = get(out, path[:-1])
            del parent[path[-1]]
            continue
        if not e.field:
            raise EditError([msg(e.element, "edit_no_field")])
        node = get(out, path)
        *keys, last = e.field.split(".")
        for k in keys:
            if not isinstance(node, dict):
                raise EditError([msg(f"{e.element}.{e.field}", "edit_bad_field")])
            node = cast(dict[str, Any], node).setdefault(k, {})
        if not isinstance(node, dict):
            raise EditError([msg(f"{e.element}.{e.field}", "edit_bad_field")])
        cast(dict[str, Any], node)[last] = copy.deepcopy(e.value)
    return out, parse_spec(out)


def parse_set(text: str) -> Edit:
    """`<id>.<field>=<yaml value>`; the id is the longest prefix before the first '.'+field."""
    if "=" not in text or "." not in text.split("=", 1)[0]:
        raise EditError([msg(text, "edit_bad_set")])
    target, raw = text.split("=", 1)
    element, field = target.split(".", 1)
    return Edit(op="set", element=element, field=field, value=yaml.safe_load(raw))


def dump_yaml(data: Any) -> str:
    """Canonical YAML (key order kept; comments are not kept, D-057)."""
    dump = cast(Any, yaml).safe_dump
    return cast(str, dump(data, sort_keys=False, allow_unicode=True, width=120))


def element_calc(calc: object, element: str) -> dict[str, Any]:
    """The calc results that belong to one element id, by section name."""
    from ampergate.calc.load import CalcResult

    assert isinstance(calc, CalcResult)
    out: dict[str, Any] = {}
    if element in calc.circuits:
        out["circuit"] = calc.circuits[element].model_dump(mode="json")
    if element in calc.panels:
        out["panel"] = calc.panels[element].model_dump(mode="json")
    if calc.selection is not None and element in calc.selection.items:
        out["selection"] = calc.selection.items[element].model_dump(mode="json")
    if calc.voltage_drop is not None and element in calc.voltage_drop.items:
        out["voltage_drop"] = calc.voltage_drop.items[element].model_dump(mode="json")
    if calc.modules is not None and element in calc.modules.panels:
        out["modules"] = calc.modules.panels[element].model_dump(mode="json")
    if calc.earthing is not None and element in calc.earthing.electrodes:
        out["earthing"] = calc.earthing.electrodes[element].model_dump(mode="json")
    if calc.lighting is not None and element in calc.lighting.rooms:
        out["lighting"] = calc.lighting.rooms[element].model_dump(mode="json")
    if element == "lightning" and calc.lightning is not None:
        out["lightning"] = calc.lightning.model_dump(mode="json")
    if element == "compensation" and calc.compensation is not None:
        out["compensation"] = calc.compensation.model_dump(mode="json")
    return out
