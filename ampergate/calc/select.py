# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Cable and breaker selection from a data pack.

Runs only when the spec cites a source for the coordination rule
(`limits.cable_breaker_coordination`) and selects a data pack. With I_B the design
current, I_n the breaker rated current and I_z the cable ampacity for the installation
method (all from the data pack, no correction factors):

- breaker: the smallest I_n with I_B <= I_n, searching the default series in order
  (only series offering the element's pole count: 1 or 3);
- cable: the smallest cross-section of the default cable type (1- or 3-phase) with
  I_n <= I_z and, when the spec gives one for the element kind, mm2 >= the minimum.

A given breaker or cable is checked with the same inequalities instead of selected.
Design current: circuit current; feeder of a three-phase panel: the largest phase
current; of a single-phase panel: its current (calc/load.py).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from ampergate.data.model import CableType, DataPack
from ampergate.spec.model import BreakerSpec, CableSpec, Spec

Problem = Literal[
    "breaker-below-design-current",
    "cable-below-breaker",
    "cable-below-min",
    "no-breaker",
    "no-cable",
]


class _R(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class BreakerChoice(_R):
    series: str
    rated_a: float
    given: bool


class CableChoice(_R):
    type: str
    mm2: float
    method: str | None
    ampacity_a: float | None
    given: bool


class Selection(_R):
    id: str
    kind: Literal["feeder", "lighting", "socket", "fixed-load", "motor"]
    phases: Literal[1, 3]
    design_current_a: float
    breaker: BreakerChoice | None
    cable: CableChoice | None
    min_mm2: float | None
    problems: list[Problem]


class SelectionResult(_R):
    pack: str
    pack_status: Literal["illustrative", "unverified", "verified"]
    rule_source: str
    rule_verified: bool
    items: dict[str, Selection]


def _breaker(
    given: BreakerSpec | None, series: list[str], pack: DataPack, phases: int, ib: float, problems: list[Problem]
) -> BreakerChoice | None:
    if given is not None:
        if given.rated_a < ib:
            problems.append("breaker-below-design-current")
        return BreakerChoice(series=given.series, rated_a=given.rated_a, given=True)
    for key in series:
        bs = pack.breaker_series[key]
        if phases not in bs.poles:
            continue
        for rated in bs.rated_a:
            if rated >= ib:
                return BreakerChoice(series=key, rated_a=rated, given=False)
    problems.append("no-breaker")
    return None


def _cable(
    given: CableSpec | None,
    default_type: str | None,
    pack: DataPack,
    method: str | None,
    rated: float,
    min_mm2: float | None,
    problems: list[Problem],
) -> CableChoice | None:
    if given is not None:
        ct = pack.cable_types[given.type]
        size = next(s for s in ct.sizes if s.mm2 == given.mm2)
        iz = size.ampacity_a.get(method) if method is not None else None
        if iz is None:
            problems.append("no-cable")
        elif iz < rated:
            problems.append("cable-below-breaker")
        if min_mm2 is not None and given.mm2 < min_mm2:
            problems.append("cable-below-min")
        return CableChoice(type=given.type, mm2=given.mm2, method=method, ampacity_a=iz, given=True)
    if default_type is None:
        return None
    ct: CableType = pack.cable_types[default_type]
    if method is not None:
        for size in ct.sizes:
            iz = size.ampacity_a.get(method)
            if iz is not None and iz >= rated and (min_mm2 is None or size.mm2 >= min_mm2):
                return CableChoice(type=default_type, mm2=size.mm2, method=method, ampacity_a=iz, given=False)
    problems.append("no-cable")
    return None


def select(spec: Spec, phase_current: dict[str, float], pack: DataPack) -> SelectionResult | None:
    """Select or check breaker and cable for every feeder and non-spare circuit.

    `phase_current` maps element id to design current (A). Returns None without a cited rule.
    """
    rule = spec.limits.cable_breaker_coordination
    if rule is None:
        return None
    d = spec.project.defaults
    mins = spec.limits.min_cross_section_mm2
    items: dict[str, Selection] = {}

    def one(
        eid: str,
        kind: Literal["feeder", "lighting", "socket", "fixed-load", "motor"],
        phases: Literal[1, 3],
        method: str | None,
        cable: CableSpec | None,
        breaker: BreakerSpec | None,
    ) -> None:
        problems: list[Problem] = []
        ib = phase_current[eid]
        series = d.breaker_series if d is not None else []
        choice = None if breaker is None and d is None else _breaker(breaker, series, pack, phases, ib, problems)
        default_type = None if d is None else (d.cable_type_3ph if phases == 3 else d.cable_type_1ph)
        method = method or (d.installation if d is not None else None)
        min_limit = mins.get(kind)
        min_mm2 = min_limit.value if min_limit is not None else None
        cab = None
        if choice is not None:
            cab = _cable(cable, default_type, pack, method, choice.rated_a, min_mm2, problems)
        items[eid] = Selection(
            id=eid,
            kind=kind,
            phases=phases,
            design_current_a=ib,
            breaker=choice,
            cable=cab,
            min_mm2=min_mm2,
            problems=problems,
        )

    for p in spec.panels:
        if p.feeder is not None:
            f = p.feeder
            one(p.id, "feeder", p.phases, f.installation, f.cable, f.breaker)
    for c in spec.circuits:
        if c.kind == "spare":
            continue
        one(c.id, c.kind, 3 if c.phase == "L123" else 1, c.installation, c.cable, c.breaker)
    return SelectionResult(
        pack=pack.header.name,
        pack_status=pack.status(),
        rule_source=rule.source,
        rule_verified=rule.verified,
        items=items,
    )
