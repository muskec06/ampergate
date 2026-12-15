# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Template expansion and tree checks: SpecFile -> Spec with stable ids."""

from __future__ import annotations

from typing import Literal

from ampergate.spec.model import ID_RE, Circuit, CircuitEntry, Feeder, Panel, PanelEntry, Spec, SpecFile


class SpecError(Exception):
    """Spec validation failed; `lines` holds one message per problem."""

    def __init__(self, lines: list[str]) -> None:
        super().__init__("\n".join(lines))
        self.lines = lines


def _circuits(panel_id: str, entries: list[CircuitEntry]) -> list[Circuit]:
    return [
        Circuit(
            id=f"{panel_id}-{c.id}",
            panel_id=panel_id,
            kind=c.kind,
            power_w=c.power_w,
            count=c.count,
            unit_power_w=c.unit_power_w,
            phase=c.phase,
            length_m=c.length_m,
            power_factor=c.power_factor,
            installation=c.installation,
            cable=c.cable,
            breaker=c.breaker,
        )
        for c in entries
    ]


def _phases(spec: SpecFile, parent: str | None, feeder: Feeder | None) -> Literal[1, 3]:
    """Phase count of a panel: feeder.phases, else 1 behind a single-phase meter, else the supply's."""
    if parent is None:
        return spec.supply.phases
    if feeder is not None and feeder.phases is not None:
        return feeder.phases
    if feeder is not None and feeder.meter is not None and feeder.meter.kind == "single-phase":
        return 1
    return spec.supply.phases


def _instances(entry: PanelEntry, spec: SpecFile, errors: list[str]) -> list[Panel]:
    assert entry.template is not None
    tpl = spec.panel_templates.get(entry.template)
    if tpl is None:
        errors.append(f"panels[{entry.id}].template: unknown template '{entry.template}'")
        return []
    if entry.count is not None:
        pairs = [(f"{entry.id}-{n}", str(n)) for n in range(1, entry.count + 1)]
    else:
        pairs = [(i, i) for i in entry.ids or []]
    base = entry.name or tpl.name
    return [
        Panel(
            id=pid,
            name=f"{base} {suffix}",
            parent=entry.parent,
            feeder=entry.feeder or tpl.feeder,
            phases=_phases(spec, entry.parent, entry.feeder or tpl.feeder),
            demand_factor=entry.demand_factor or tpl.demand_factor,
            declared_power_w=tpl.declared_power_w,
            template=entry.template,
            circuits=_circuits(pid, tpl.circuits),
        )
        for pid, suffix in pairs
    ]


def _check_tree(panels: list[Panel], errors: list[str]) -> None:
    seen: dict[str, str] = {}
    for p in panels:
        for eid, field in [(p.id, "id"), *((c.id, "id") for c in p.circuits)]:
            if not ID_RE.match(eid):
                errors.append(f"panels[{p.id}].{field}: id '{eid}' must match [a-z0-9][a-z0-9-]*")
            if eid in seen:
                errors.append(f"panels[{p.id}].{field}: duplicate id '{eid}' (also {seen[eid]})")
            else:
                seen[eid] = f"panels[{p.id}]"
    ids = {p.id for p in panels}
    roots = [p.id for p in panels if p.parent is None]
    if len(roots) != 1:
        errors.append(f"panels: exactly one root panel (no parent) is required, found {len(roots)}: {roots}")
    parent = {p.id: p.parent for p in panels}
    for p in panels:
        if p.parent is not None and p.parent not in ids:
            errors.append(f"panels[{p.id}].parent: unknown panel '{p.parent}'")
    for p in panels:
        cur: str | None = p.id
        visited: set[str] = set()
        while cur is not None and cur in parent:
            if cur in visited:
                errors.append(f"panels[{p.id}].parent: cycle in the panel tree")
                break
            visited.add(cur)
            cur = parent[cur]


def _check_phases(spec: SpecFile, panels: list[Panel], errors: list[str]) -> None:
    by_id = {p.id: p for p in panels}
    for p in panels:
        if p.phases > spec.supply.phases:
            errors.append(f"panels[{p.id}].feeder.phases: 3 phases on a single-phase supply")
        parent = by_id.get(p.parent) if p.parent is not None else None
        if parent is not None and parent.phases == 1 and p.phases == 3:
            errors.append(f"panels[{p.id}].feeder.phases: three-phase panel under single-phase panel '{parent.id}'")
        if p.phases == 1:
            for c in p.circuits:
                if c.phase is not None:
                    errors.append(f"circuits[{c.id}].phase: not allowed in single-phase panel '{p.id}'")


def expand(spec: SpecFile) -> Spec:
    """Expand templates into concrete panels and circuits; check ids and the panel tree."""
    errors: list[str] = []
    panels: list[Panel] = []
    for entry in spec.panels:
        if entry.template is not None:
            panels.extend(_instances(entry, spec, errors))
        else:
            assert entry.name is not None
            panels.append(
                Panel(
                    id=entry.id,
                    name=entry.name,
                    parent=entry.parent,
                    feeder=entry.feeder,
                    phases=_phases(spec, entry.parent, entry.feeder),
                    demand_factor=entry.demand_factor,
                    declared_power_w=entry.declared_power_w,
                    circuits=_circuits(entry.id, entry.circuits),
                )
            )
    _check_tree(panels, errors)
    _check_phases(spec, panels, errors)
    if errors:
        raise SpecError(errors)
    return Spec(project=spec.project, supply=spec.supply, limits=spec.limits, panels=panels)
