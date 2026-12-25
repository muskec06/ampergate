# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Template expansion and tree checks: SpecFile -> Spec with stable ids."""

from __future__ import annotations

from typing import Literal

from ampergate.i18n.errors import AgError, Msg, msg
from ampergate.spec.model import (
    ID_RE,
    Circuit,
    CircuitEntry,
    Feeder,
    Panel,
    PanelEntry,
    PlumbingRiserX,
    Spec,
    SpecFile,
    WeakSystemX,
)


class SpecError(AgError):
    """Spec validation failed; one message per problem (`lines` in English, `render(lang)`)."""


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


def _instances(entry: PanelEntry, spec: SpecFile, errors: list[Msg]) -> list[Panel]:
    assert entry.template is not None
    tpl = spec.panel_templates.get(entry.template)
    if tpl is None:
        errors.append(msg(f"panels[{entry.id}].template", "spec_unknown_template", template=entry.template))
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
            level=entry.level,
            feeder=entry.feeder or tpl.feeder,
            phases=_phases(spec, entry.parent, entry.feeder or tpl.feeder),
            demand_factor=entry.demand_factor or (tpl.demand_factor if entry.demand_method is None else None),
            demand_method=entry.demand_method or (tpl.demand_method if entry.demand_factor is None else None),
            declared_power_w=tpl.declared_power_w,
            enclosure=entry.enclosure or tpl.enclosure,
            template=entry.template,
            circuits=_circuits(pid, tpl.circuits),
        )
        for pid, suffix in pairs
    ]


def _check_tree(panels: list[Panel], errors: list[Msg]) -> None:
    seen: dict[str, str] = {}
    for p in panels:
        for eid, field in [(p.id, "id"), *((c.id, "id") for c in p.circuits)]:
            if not ID_RE.match(eid):
                errors.append(msg(f"panels[{p.id}].{field}", "spec_bad_id", id=eid))
            if eid in seen:
                errors.append(msg(f"panels[{p.id}].{field}", "spec_duplicate_id", id=eid, other=seen[eid]))
            else:
                seen[eid] = f"panels[{p.id}]"
    ids = {p.id for p in panels}
    roots = [p.id for p in panels if p.parent is None]
    if len(roots) != 1:
        errors.append(msg("panels", "spec_one_root", count=len(roots), roots=roots))
    parent = {p.id: p.parent for p in panels}
    for p in panels:
        if p.parent is not None and p.parent not in ids:
            errors.append(msg(f"panels[{p.id}].parent", "spec_unknown_parent", parent=p.parent))
    for p in panels:
        cur: str | None = p.id
        visited: set[str] = set()
        while cur is not None and cur in parent:
            if cur in visited:
                errors.append(msg(f"panels[{p.id}].parent", "spec_cycle"))
                break
            visited.add(cur)
            cur = parent[cur]


def _check_phases(spec: SpecFile, panels: list[Panel], errors: list[Msg]) -> None:
    by_id = {p.id: p for p in panels}
    for p in panels:
        if p.phases > spec.supply.phases:
            errors.append(msg(f"panels[{p.id}].feeder.phases", "spec_3ph_on_1ph"))
        parent = by_id.get(p.parent) if p.parent is not None else None
        if parent is not None and parent.phases == 1 and p.phases == 3:
            errors.append(msg(f"panels[{p.id}].feeder.phases", "spec_3ph_under_1ph", parent=parent.id))
        if p.phases == 1:
            for c in p.circuits:
                if c.phase is not None:
                    errors.append(msg(f"circuits[{c.id}].phase", "spec_phase_in_1ph", panel=p.id))


def expand(spec: SpecFile) -> Spec:
    """Expand templates into concrete panels and circuits; check ids and the panel tree."""
    errors: list[Msg] = []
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
                    level=entry.level,
                    feeder=entry.feeder,
                    phases=_phases(spec, entry.parent, entry.feeder),
                    demand_factor=entry.demand_factor,
                    demand_method=entry.demand_method,
                    declared_power_w=entry.declared_power_w,
                    enclosure=entry.enclosure,
                    circuits=_circuits(entry.id, entry.circuits),
                )
            )
    _check_tree(panels, errors)
    _check_phases(spec, panels, errors)
    if not errors:
        panels = _levels(spec, panels, errors)
    _check_site(spec, panels, errors)
    weak = _weak_current(spec, panels, errors)
    plumbing = _plumbing(spec, panels, {w.id for w in weak}, errors)
    if errors:
        raise SpecError(errors)
    return Spec(
        project=spec.project,
        supply=spec.supply,
        document=spec.document,
        building=spec.building,
        site=spec.site,
        earthing=spec.earthing,
        compensation=spec.compensation,
        generator=spec.generator,
        substation=spec.substation,
        weak_current=weak,
        plumbing=plumbing,
        rooms=spec.rooms,
        lightning=spec.lightning,
        limits=spec.limits,
        panels=panels,
    )


def _levels(spec: SpecFile, panels: list[Panel], errors: list[Msg]) -> list[Panel]:
    """Panels with their storey: own `level`, else the nearest ancestor's; the root must name one."""
    known = {x.id for x in spec.building.levels} if spec.building is not None else set[str]()
    for p in panels:
        if p.level is not None and p.level not in known:
            errors.append(msg(f"panels[{p.id}].level", "spec_unknown_level", level=p.level))
        elif p.level is None and p.parent is None and spec.building is not None:
            errors.append(msg(f"panels[{p.id}].level", "spec_level_root"))
    by_id = {p.id: p for p in panels}

    def level(p: Panel) -> str | None:
        return p.level if p.level is not None or p.parent is None else level(by_id[p.parent])

    return [p.model_copy(update={"level": level(p)}) for p in panels]


def _weak_current(spec: SpecFile, panels: list[Panel], errors: list[Msg]) -> list[WeakSystemX]:
    """Outlets per concrete panel (a panel id key wins over its template key); head defaults to the
    root panel and must be the panel itself or an ancestor of every panel with outlets."""
    by_id = {p.id: p for p in panels}
    templates = set(spec.panel_templates)
    used = set(by_id) | {c.id for p in panels for c in p.circuits} | {e.id for e in spec.earthing.electrodes}
    roots = [p.id for p in panels if p.parent is None]
    out: list[WeakSystemX] = []
    seen: set[str] = set()
    for ws in spec.weak_current.systems:
        where = f"weak_current.systems[{ws.id}]"
        if ws.id in used or ws.id in seen:
            errors.append(msg(f"{where}.id", "spec_duplicate_id", id=ws.id, other="panels"))
        seen.add(ws.id)
        for key in ws.outlets:
            if key not in by_id and key not in templates:
                errors.append(msg(f"{where}.outlets", "spec_unknown_outlet_key", key=key))
        head = ws.head or (roots[0] if roots else "")
        if head not in by_id:
            errors.append(msg(f"{where}.head", "spec_unknown_panel", panel=head))
            continue
        counts: dict[str, int] = {}
        for p in panels:
            n = ws.outlets.get(p.id, ws.outlets.get(p.template, 0) if p.template is not None else 0)
            if n <= 0:
                continue
            chain, cur = [p.id], p.parent
            while cur is not None:
                chain.append(cur)
                cur = by_id[cur].parent if cur in by_id else None
            if head not in chain:
                errors.append(msg(f"{where}.head", "spec_weak_head", head=head, panel=p.id))
            counts[p.id] = n
        out.append(
            WeakSystemX(
                id=ws.id,
                kind=ws.kind,
                name=ws.name,
                head=head,
                outlets=counts,
                cable=ws.cable,
                outlet_allowance_m=ws.outlet_allowance_m,
            )
        )
    return out


def _ancestors(by_id: dict[str, Panel], pid: str) -> list[str]:
    chain, cur = [pid], by_id[pid].parent
    while cur is not None:
        chain.append(cur)
        cur = by_id[cur].parent if cur in by_id else None
    return chain


def _plumbing(spec: SpecFile, panels: list[Panel], taken: set[str], errors: list[Msg]) -> list[PlumbingRiserX]:
    """Fixtures per concrete panel (a panel id key wins over its template key); head defaults to the
    root panel and must be the panel itself or an ancestor of every panel with fixtures."""
    by_id = {p.id: p for p in panels}
    templates = set(spec.panel_templates)
    used = set(by_id) | {c.id for p in panels for c in p.circuits} | taken
    roots = [p.id for p in panels if p.parent is None]
    out: list[PlumbingRiserX] = []
    seen: set[str] = set()
    for r in spec.plumbing.risers:
        where = f"plumbing.risers[{r.id}]"
        if r.id in used or r.id in seen:
            errors.append(msg(f"{where}.id", "spec_duplicate_id", id=r.id, other="panels"))
        seen.add(r.id)
        for key in r.fixtures:
            if key not in by_id and key not in templates:
                errors.append(msg(f"{where}.fixtures", "spec_unknown_outlet_key", key=key))
        head = r.head or (roots[0] if roots else "")
        if head not in by_id:
            errors.append(msg(f"{where}.head", "spec_unknown_panel", panel=head))
            continue
        per: dict[str, dict[str, int]] = {}
        for p in panels:
            given = r.fixtures.get(p.id, r.fixtures.get(p.template, {}) if p.template is not None else {})
            counts = {k: n for k, n in given.items() if n > 0}
            if not counts:
                continue
            if head not in _ancestors(by_id, p.id):
                errors.append(msg(f"{where}.head", "spec_weak_head", head=head, panel=p.id))
            per[p.id] = counts
        out.append(PlumbingRiserX(id=r.id, kind=r.kind, name=r.name, head=head, fixtures=per))
    return out


def _check_site(spec: SpecFile, panels: list[Panel], errors: list[Msg]) -> None:
    """Electrode ids unique and distinct from panel and circuit ids; compensation panel exists."""
    used = {p.id for p in panels} | {c.id for p in panels for c in p.circuits}
    seen: set[str] = set()
    for e in spec.earthing.electrodes:
        if e.id in seen or e.id in used:
            other = "earthing.electrodes" if e.id in seen else "panels"
            errors.append(msg(f"earthing.electrodes[{e.id}].id", "spec_duplicate_id", id=e.id, other=other))
        seen.add(e.id)
    for r in spec.rooms:
        if r.id in seen or r.id in used:
            errors.append(
                msg(f"rooms[{r.id}].id", "spec_duplicate_id", id=r.id, other="rooms" if r.id in seen else "panels")
            )
        seen.add(r.id)
        if r.panel is not None and r.panel not in {p.id for p in panels}:
            errors.append(msg(f"rooms[{r.id}].panel", "spec_unknown_panel", panel=r.panel))
    if spec.lightning is not None:
        electrodes = {e.id for e in spec.earthing.electrodes}
        for eid in spec.lightning.electrodes:
            if eid not in electrodes:
                errors.append(msg("lightning.electrodes", "spec_unknown_electrode", id=eid))
    comp = spec.compensation
    if comp is not None and comp.panel not in {p.id for p in panels}:
        errors.append(msg("compensation.panel", "spec_unknown_panel", panel=comp.panel))
    sub = spec.substation
    if sub is not None:
        if spec.supply.source is None or spec.supply.source.kind != "transformer":
            errors.append(msg("substation", "spec_substation_source"))
        ids = [sub.id, sub.transformer.id, *(c.id for c in sub.mv_cells)]
        for i, x in enumerate(ids):
            if x in used or x in ids[:i]:
                errors.append(msg("substation", "spec_duplicate_id", id=x, other="substation"))
    gen = spec.generator
    if gen is not None:
        if gen.id in used or gen.id in seen:
            errors.append(msg("generator.id", "spec_duplicate_id", id=gen.id, other="panels"))
        for pid in gen.panels:
            if pid not in {p.id for p in panels}:
                errors.append(msg("generator.panels", "spec_unknown_panel", panel=pid))
        circuits = {c.id for p in panels for c in p.circuits}
        for cid in gen.circuits:
            if cid not in circuits:
                errors.append(msg("generator.circuits", "spec_unknown_circuit", id=cid))
