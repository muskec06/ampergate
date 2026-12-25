# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Built-in checks. They hold no regulation value: limits come from the rule profile merged with
the spec's own `limits` (ampergate/rules/profile.py); each finding records the limit's origin.

- AG-SPEC-001 (warning): a panel with no circuits, no declared power and no child panels.
- AG-BAL-001 (warning): three-phase panel imbalance above `limits.phase_imbalance_pct`
  (imbalance as defined in ampergate/calc/load.py). Not checked when the limit is absent.
- AG-SEL-001..005 (error): cable/breaker selection problems (ampergate/calc/select.py), with the
  source of `limits.cable_breaker_coordination`; AG-SEL-004 cites the minimum cross-section limit.
  Not checked without a data pack or without the cited rule.
- AG-VD-001 (error): voltage drop above `limits.voltage_drop_pct` (per element kind; circuits
  fall back to `final`; scope segment or cumulative). Unverified while the formula source is.
"""

from __future__ import annotations

import hashlib
import json
from typing import Literal

from ampergate.calc.load import CalcResult
from ampergate.calc.shortcircuit import MIN_SOURCE, SEL_SOURCE
from ampergate.data import load_pack
from ampergate.layout.rows import layout_rows
from ampergate.layout.template import load_template, missing_required
from ampergate.report.model import Finding, PackRef, ProfileRef, Report, Severity, Skipped, sort_findings
from ampergate.rules.profile import load_profile
from ampergate.spec.model import Limit, Spec

STRUCTURAL_SOURCE = "ampergate structural check (no regulation value)"


def canonical_json(spec: Spec) -> str:
    """The expanded spec as canonical JSON (sorted keys, no spaces)."""
    return json.dumps(spec.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def spec_hash(spec: Spec) -> str:
    """SHA-256 of the expanded spec as canonical JSON."""
    return hashlib.sha256(canonical_json(spec).encode("utf-8")).hexdigest()


def _empty_panels(spec: Spec) -> list[Finding]:
    parents = {p.parent for p in spec.panels}
    return [
        Finding(
            rule_id="AG-SPEC-001",
            severity="warning",
            element_id=p.id,
            value=None,
            limit=None,
            unit=None,
            source=STRUCTURAL_SOURCE,
            verified=True,
        )
        for p in spec.panels
        if not p.circuits and p.declared_power_w is None and p.id not in parents
    ]


def _compensation(spec: Spec, calc: CalcResult, skipped: list[Skipped]) -> list[Finding]:
    """AG-COMP-001: reactive/active power after compensation above the profile's limit (band chosen
    by the bank panel's apparent demand before compensation). AG-COMP-002: the target power factor
    is not reached with the step series (or no series is given)."""
    comp = calc.compensation
    if comp is None or spec.compensation is None:
        return []
    out: list[Finding] = []
    if not comp.reached:
        out.append(
            Finding(
                rule_id="AG-COMP-002",
                severity="warning",
                element_id=comp.panel,
                value=round(comp.required_var / 1000, 2),
                limit=None,
                unit="kvar",
                source=spec.compensation.source,
                verified=spec.compensation.verified,
                limit_origin="spec",
            )
        )
    bands = [r for r in spec.limits.reactive_ratio_pct if r.min_va <= comp.apparent_va]
    if not bands:
        skipped.append(Skipped(rule_id="AG-COMP-001", reason="no-limit"))
        return out
    lim = max(bands, key=lambda r: r.min_va)
    ratio = round(comp.ratio_after_pct, 2)
    if ratio > lim.value:
        out.append(
            Finding(
                rule_id="AG-COMP-001",
                severity="warning",
                element_id=comp.panel,
                value=ratio,
                limit=lim.value,
                unit="%",
                source=lim.source,
                verified=lim.verified,
                limit_origin=spec.limit_origins.get(f"reactive_ratio_pct.{lim.min_va:g}", "spec"),
            )
        )
    return out


def _earthing(spec: Spec, calc: CalcResult, skipped: list[Skipped]) -> list[Finding]:
    """AG-EARTH-001: even the no-coupling parallel value of all electrodes is above the limit.
    AG-EARTH-002: the smallest single electrode is above the limit while the lower bound is not;
    the combined value depends on mutual coupling (not calculated). AG-EARTH-003: no soil
    resistivity, or an electrode without a formula."""
    er = calc.earthing
    if er is None:
        return []
    out: list[Finding] = []

    def finding(rule: str, sev: Severity, eid: str, value: float | None, lim: Limit | None) -> Finding:
        return Finding(
            rule_id=rule,
            severity=sev,
            element_id=eid,
            value=None if value is None else round(value, 2),
            limit=None if lim is None else lim.value,
            unit=None if value is None else "ohm",
            source=lim.source if lim is not None else er.formula_source,
            verified=lim.verified if lim is not None else er.formula_verified,
            limit_origin=_origin(spec, "earth_resistance_ohm") if lim is not None else "builtin",
        )

    for e in er.electrodes.values():
        if e.resistance_ohm is None:
            out.append(finding("AG-EARTH-003", "info", e.id, None, None))
    lim = spec.limits.earth_resistance_ohm
    if lim is None:
        skipped.append(Skipped(rule_id="AG-EARTH-001", reason="no-limit"))
        return out
    if er.lower_bound_ohm is None or er.best_single_ohm is None:
        return out
    if round(er.lower_bound_ohm, 2) > lim.value:
        out.append(finding("AG-EARTH-001", "error", "earthing", er.lower_bound_ohm, lim))
    elif round(er.best_single_ohm, 2) > lim.value:
        out.append(finding("AG-EARTH-002", "warning", "earthing", er.best_single_ohm, lim))
    return out


def _lighting(spec: Spec, calc: CalcResult) -> list[Finding]:
    """AG-LUX-001: achieved average illuminance below the room's required value (limit and source
    from the spec room). AG-LUX-002: the utilisation factor was read outside the pack's room-index
    range or for other reflectances than the pack's table."""
    lr = calc.lighting
    if lr is None:
        return []
    out: list[Finding] = []
    rooms = {r.id: r for r in spec.rooms}
    for res in lr.rooms.values():
        req = rooms[res.id].required_lux
        if round(res.achieved_lux) < req.value:
            out.append(
                Finding(
                    rule_id="AG-LUX-001",
                    severity="error",
                    element_id=res.id,
                    value=round(res.achieved_lux),
                    limit=req.value,
                    unit="lx",
                    source=req.source,
                    verified=req.verified,
                    limit_origin="spec",
                )
            )
        if res.uf_clamped or res.uf_reflectance_mismatch:
            out.append(
                Finding(
                    rule_id="AG-LUX-002",
                    severity="warning",
                    element_id=res.id,
                    value=round(res.utilisation, 2),
                    limit=None,
                    unit=None,
                    source=lr.formula_source,
                    verified=lr.formula_verified,
                    limit_origin="builtin",
                )
            )
    return out


def _lightning(spec: Spec, calc: CalcResult) -> list[Finding]:
    """AG-LPS-001: fewer designed down conductors than required by the cited spacing and least
    count. AG-LPS-002: designed roof mesh wider than the cited largest mesh."""
    lr, lp = calc.lightning, spec.lightning
    if lr is None or lp is None:
        return []
    out: list[Finding] = []
    if lr.designed_down < lr.required_down:
        spacing = lp.max_down_spacing_m
        out.append(
            Finding(
                rule_id="AG-LPS-001",
                severity="error",
                element_id="lightning",
                value=lr.designed_down,
                limit=lr.required_down,
                unit=None,
                source=f"{spacing.source}; {lp.min_down_conductors.source}",
                verified=spacing.verified and lp.min_down_conductors.verified,
                limit_origin="spec",
            )
        )
    if lr.mesh_m > lp.max_mesh_m.value:
        out.append(
            Finding(
                rule_id="AG-LPS-002",
                severity="error",
                element_id="lightning",
                value=lr.mesh_m,
                limit=lp.max_mesh_m.value,
                unit="m",
                source=lp.max_mesh_m.source,
                verified=lp.max_mesh_m.verified,
                limit_origin="spec",
            )
        )
    return out


def _transformer(spec: Spec, calc: CalcResult, skipped: list[Skipped]) -> list[Finding]:
    """AG-TR-001 (warning): transformer loading above the profile limit `transformer_loading_pct`.
    AG-TR-002 (info): main incoming device rated below the transformer LV rated current (value: I_n,
    limit: device rating)."""
    tr = calc.transformer
    if tr is None:
        return []
    out: list[Finding] = []
    lim = spec.limits.transformer_loading_pct
    if lim is None:
        skipped.append(Skipped(rule_id="AG-TR-001", reason="no-limit"))
    elif tr.loading_pct > lim.value:
        out.append(
            Finding(
                rule_id="AG-TR-001",
                severity="warning",
                element_id=tr.id,
                value=round(tr.loading_pct, 3),
                limit=lim.value,
                unit="%",
                source=lim.source,
                verified=lim.verified,
                limit_origin=_origin(spec, "transformer_loading_pct"),
            )
        )
    if tr.incoming_rated_a is not None and tr.incoming_rated_a < tr.in_lv_a:
        out.append(
            Finding(
                rule_id="AG-TR-002",
                severity="info",
                element_id=tr.id,
                value=round(tr.in_lv_a, 3),
                limit=tr.incoming_rated_a,
                unit="A",
                source=f"I_n = S_n / (sqrt(3) U); incoming device {tr.incoming_device} (D-085)",
                verified=False,
            )
        )
    return out


def _weak_current(calc: CalcResult) -> list[Finding]:
    """AG-WC-001 (warning): a weak-current space whose riser length cannot be estimated because a
    panel on its path has no feeder length (element: the space's panel id)."""
    return [
        Finding(
            rule_id="AG-WC-001",
            severity="warning",
            element_id=b.panel,
            value=None,
            limit=None,
            unit=None,
            source=f"weak-current system {ws.id}: riser length = sum of panel feeder lengths (D-081)",
            verified=False,
        )
        for ws in calc.weak_current
        for b in ws.boxes
        if b.riser_m is None
    ]


def _without_pack(spec: Spec) -> list[Skipped]:
    """Spec sections whose calculation needs a data pack: reported as not checked without one."""
    sections = {
        "AG-LUX-001": bool(spec.rooms),
        "AG-GEN-001": spec.generator is not None,
        "AG-PL-001": bool(spec.plumbing),
    }
    return [Skipped(rule_id=r, reason="no-data-pack") for r, given in sections.items() if given]


def _plumbing(calc: CalcResult) -> list[Finding]:
    """AG-PL-001 (error): no pipe step in the data pack covers a riser segment's cumulative units
    (element: the segment's panel id; value: units; limit: the largest step's max units)."""
    return [
        Finding(
            rule_id="AG-PL-001",
            severity="error",
            element_id=s.panel,
            value=round(s.units, 3),
            limit=r.largest_step_units,
            unit=None,
            source=f"plumbing riser {r.id}: data pack {r.pack} pipe_steps {r.service} ({r.step_source or '-'}) (D-089)",
            verified=r.pack_verified,
        )
        for r in calc.plumbing
        for s in r.segments
        if s.dn is None
    ]


def _generator(calc: CalcResult, skipped: list[Skipped]) -> list[Finding]:
    """AG-GEN-001: no generator set in the pack covers the required apparent and active power
    (value: required kVA, limit: largest set in the pack). AG-GEN-002 (warning): load while the largest
    backed motor starts above the set's motor-start kVA (catalogue, at its voltage dip)."""
    g = calc.generator
    if g is None:
        return []
    derating = f"; derating {g.derating:g} ({g.derating_source})" if g.derating_source else ""
    if g.chosen is not None:
        if g.motor is None:
            return []
        if g.start_load_kva is None or g.set_motor_start_kva is None:
            skipped.append(Skipped(rule_id="AG-GEN-002", reason="no-motor-start-data"))
            return []
        if g.start_load_kva <= g.set_motor_start_kva:
            return []
        dip = "-" if g.set_dip_pct is None else f"{g.set_dip_pct:g} %"
        return [
            Finding(
                rule_id="AG-GEN-002",
                severity="warning",
                element_id=g.id,
                value=round(g.start_load_kva, 3),
                limit=g.set_motor_start_kva,
                unit="kVA",
                source=(
                    f"data pack {g.pack} ({g.chosen}, motor-start kVA at {dip} dip); "
                    f"start multiple {g.multiple:g} ({g.multiple_source}); motor {g.motor}{derating}"
                ),
                verified=False,
            )
        ]
    return [
        Finding(
            rule_id="AG-GEN-001",
            severity="error",
            element_id=g.id,
            value=round(g.required_kva, 3),
            limit=g.largest_kva,
            unit="kVA",
            source=f"data pack {g.pack}{derating}",
            verified=False,
        )
    ]


def _selectivity(spec: Spec, calc: CalcResult, skipped: list[Skipped]) -> list[Finding]:
    """AG-SEL-101 (warning): rated-current ratio upstream/downstream below the profile limit
    `selectivity_ratio` (element: downstream). AG-SEL-102 (info), once per upstream device: the largest
    fault current at its downstream devices is above its instantaneous trip current, so selectivity in
    the short-circuit zone needs the manufacturer's table (value kA, limit: instantaneous trip in kA)."""
    sc = calc.short_circuit
    if sc is None or not sc.pairs:
        return []
    out: list[Finding] = []
    lim = spec.limits.selectivity_ratio
    if lim is None:
        skipped.append(Skipped(rule_id="AG-SEL-101", reason="no-limit"))
    else:
        out += [
            Finding(
                rule_id="AG-SEL-101",
                severity="warning",
                element_id=p.downstream,
                value=round(p.ratio, 3),
                limit=lim.value,
                unit=None,
                source=lim.source,
                verified=lim.verified,
                limit_origin=_origin(spec, "selectivity_ratio"),
            )
            for p in sc.pairs
            if p.ratio is not None and p.ratio < lim.value
        ]
    worst: dict[str, float] = {}
    trip: dict[str, float] = {}
    for p in sc.pairs:
        if p.current_selective is False and p.upstream_instant_a is not None:
            worst[p.upstream] = max(worst.get(p.upstream, 0.0), p.ik3max_ka)
            trip[p.upstream] = p.upstream_instant_a
    out += [
        Finding(
            rule_id="AG-SEL-102",
            severity="info",
            element_id=up,
            value=round(worst[up], 3),
            limit=round(trip[up] / 1000, 3),
            unit="kA",
            source=f"{SEL_SOURCE}; data pack {sc.pack}",
            verified=False,
        )
        for up in worst
    ]
    return out


def _short_circuit(calc: CalcResult) -> list[Finding]:
    """AG-SC-001: breaking capacity below the maximum three-phase fault current at the device's busbar
    (value: fault current, limit: breaking capacity). AG-SC-002: minimum fault current at the end of the
    protected element below the instantaneous trip current. AG-SC-003: breaking capacity not in the pack."""
    sc = calc.short_circuit
    if sc is None:
        return []
    out: list[Finding] = []
    for pt in sc.points:
        source = (
            f"data pack {sc.pack} ({pt.device}); {sc.impedances.method_source}; supply: {sc.impedances.source_text}"
        )
        if pt.breaking_ka is None:
            out.append(
                Finding(
                    rule_id="AG-SC-003",
                    severity="info",
                    element_id=pt.id,
                    value=round(pt.ik3max_ka, 3),
                    limit=None,
                    unit="kA",
                    source=source,
                    verified=False,
                )
            )
        if pt.ik1min_a is not None and pt.instant_trip_a is not None and pt.ik1min_a < pt.instant_trip_a:
            out.append(
                Finding(
                    rule_id="AG-SC-002",
                    severity="warning",
                    element_id=pt.id,
                    value=round(pt.ik1min_a, 1),
                    limit=pt.instant_trip_a,
                    unit="A",
                    source=f"data pack {sc.pack} ({pt.device}, instantaneous trip); {MIN_SOURCE}",
                    verified=False,
                )
            )
        if pt.breaking_ka is not None and pt.breaking_ka < pt.ik3max_ka:
            out.append(
                Finding(
                    rule_id="AG-SC-001",
                    severity="error",
                    element_id=pt.id,
                    value=round(pt.ik3max_ka, 3),
                    limit=pt.breaking_ka,
                    unit="kA",
                    source=source,
                    verified=False,
                )
            )
    return out


def _main_devices(calc: CalcResult) -> list[Finding]:
    """AG-MCCB-001: no catalogue MCCB with the poles reaches the required current (limit: largest rating).
    AG-BUS-001: no pack busbar reaches the incoming current. AG-HEAT-001: device losses at load above
    the main enclosure's dissipation value."""
    md = calc.main_devices
    if md is None:
        return []
    out = [
        Finding(
            rule_id="AG-MCCB-001",
            severity="error",
            element_id=d.element_id,
            value=d.required_a,
            limit=d.largest_a,
            unit="A",
            source=f"data pack {md.pack}",
            verified=False,
        )
        for d in md.devices
        if d.device is None
    ]
    incoming = md.devices[0].load_a if md.devices else 0.0
    if md.busbar is None and md.busbar_largest_a is not None:
        out.append(
            Finding(
                rule_id="AG-BUS-001",
                severity="error",
                element_id=md.panel,
                value=round(incoming, 3),
                limit=md.busbar_largest_a,
                unit="A",
                source=f"data pack {md.pack}",
                verified=False,
            )
        )
    if md.max_dissipation_w is not None and md.loss_w > md.max_dissipation_w:
        out.append(
            Finding(
                rule_id="AG-HEAT-001",
                severity="warning",
                element_id=md.panel,
                value=round(md.loss_w, 3),
                limit=md.max_dissipation_w,
                unit="W",
                source=f"data pack {md.pack} (enclosure {md.enclosure}); {md.loss_source}",
                verified=False,
            )
        )
    return out


def _enclosures(spec: Spec, calc: CalcResult) -> list[Finding]:
    """AG-ENC-001: no pack enclosure holds the modules plus spare. AG-ENC-002: the spec's fixed
    enclosure holds fewer modules than the devices need. AG-ENC-003: it holds the devices but not
    the spare (limit and source from `panel_spare_pct`)."""
    mr = calc.modules
    if mr is None:
        return []
    out: list[Finding] = []
    spare = spec.limits.panel_spare_pct
    for pm in mr.panels.values():
        if pm.enclosure is None:
            out.append(
                Finding(
                    rule_id="AG-ENC-001",
                    severity="error",
                    element_id=pm.id,
                    value=pm.total_modules,
                    limit=None,
                    unit=None,
                    source=f"data pack {mr.pack}",
                    verified=False,
                )
            )
        elif pm.capacity is not None and pm.capacity < pm.modules:
            out.append(
                Finding(
                    rule_id="AG-ENC-002",
                    severity="error",
                    element_id=pm.id,
                    value=pm.capacity,
                    limit=pm.modules,
                    unit=None,
                    source=f"data pack {mr.pack}",
                    verified=False,
                )
            )
        elif pm.capacity is not None and pm.capacity < pm.total_modules and spare is not None:
            out.append(
                Finding(
                    rule_id="AG-ENC-003",
                    severity="warning",
                    element_id=pm.id,
                    value=pm.capacity,
                    limit=pm.total_modules,
                    unit=None,
                    source=spare.source,
                    verified=spare.verified,
                    limit_origin=_origin(spec, "panel_spare_pct"),
                )
            )
    return out


def _rows(spec: Spec, calc: CalcResult) -> list[Finding]:
    """AG-ROW-001: with the row rules (layout/rows.yaml) the devices and spare need more rows
    than the enclosure has."""
    if calc.modules is None or spec.project.data_pack is None:
        return []
    pack = load_pack(spec.project.data_pack)
    out: list[Finding] = []
    for pr in layout_rows(spec, calc, pack).values():
        if pr.overflow:
            out.append(
                Finding(
                    rule_id="AG-ROW-001",
                    severity="error",
                    element_id=pr.id,
                    value=len(pr.rows),
                    limit=pack.enclosures[pr.enclosure].rows,
                    unit=None,
                    source="ampergate/layout/rows.yaml",
                    verified=False,
                )
            )
    return out


def _title_block(spec: Spec) -> list[Finding]:
    """AG-TPL-001: a title block field the drawing template requires is empty in the spec."""
    tpl = load_template(spec.project.template)
    return [
        Finding(
            rule_id="AG-TPL-001",
            severity="warning",
            element_id=f.field,
            value=None,
            limit=None,
            unit=None,
            source=f.source or tpl.source,
            verified=f.verified,
        )
        for f in missing_required(spec, tpl)
    ]


def _origin(spec: Spec, key: str) -> Literal["profile", "spec"]:
    """Where a limit key came from; limits written straight into an expanded spec count as spec."""
    return spec.limit_origins.get(key, "spec")


SEL_RULES = {
    "breaker-below-design-current": "AG-SEL-001",
    "cable-below-breaker": "AG-SEL-002",
    "no-breaker": "AG-SEL-003",
    "cable-below-min": "AG-SEL-004",
    "no-cable": "AG-SEL-005",
}


def _selection(spec: Spec, calc: CalcResult, skipped: list[Skipped]) -> list[Finding]:
    sel = calc.selection
    if sel is None:
        reason = "no-data-pack" if spec.project.data_pack is None else "no-rule"
        skipped.append(Skipped(rule_id="AG-SEL", reason=reason))
        return []
    out: list[Finding] = []
    for item in sel.items.values():
        for problem in item.problems:
            value: float | None = None
            limit: float | None = None
            unit = "A"
            source, verified = sel.rule_source, sel.rule_verified
            origin = _origin(spec, "cable_breaker_coordination")
            if problem == "breaker-below-design-current" and item.breaker is not None:
                value, limit = item.breaker.rated_a, round(item.design_current_a, 2)
            elif problem == "cable-below-breaker" and item.cable is not None and item.breaker is not None:
                value, limit = item.cable.ampacity_a, item.breaker.rated_a
            elif problem == "no-breaker":
                value = round(item.design_current_a, 2)
            elif problem == "cable-below-min" and item.cable is not None:
                value, limit, unit = item.cable.mm2, item.min_mm2, "mm2"
                lim = spec.limits.min_cross_section_mm2[item.kind]
                source, verified = lim.source, lim.verified
                origin = _origin(spec, f"min_cross_section_mm2.{item.kind}")
            elif problem == "no-cable" and item.breaker is not None:
                value = item.breaker.rated_a
            out.append(
                Finding(
                    rule_id=SEL_RULES[problem],
                    severity="error",
                    element_id=item.id,
                    value=value,
                    limit=limit,
                    unit=unit,
                    source=source,
                    verified=verified and sel.pack_status == "verified",
                    limit_origin=origin,
                )
            )
    return out


VdKind = Literal["feeder", "lighting", "socket", "fixed-load", "motor"]


def _voltage_drop(spec: Spec, calc: CalcResult, skipped: list[Skipped]) -> list[Finding]:
    vd = calc.voltage_drop
    limits = spec.limits.voltage_drop_pct
    if vd is None or not limits:
        skipped.append(Skipped(rule_id="AG-VD-001", reason="no-limit" if vd is not None else "no-cable-selection"))
        return []
    feeder: VdKind = "feeder"
    kinds: dict[str, VdKind] = dict.fromkeys((p.id for p in spec.panels), feeder)
    for c in spec.circuits:
        if c.kind != "spare":
            kinds[c.id] = c.kind
    pack_verified = calc.selection is not None and calc.selection.pack_status == "verified"
    out: list[Finding] = []
    for item in vd.items.values():
        kind = kinds[item.id]
        key = kind if kind in limits else "final"
        limit = limits.get(kind) or (limits.get("final") if kind != "feeder" else None)
        if limit is None:
            continue
        value = round(item.drop_pct if limit.scope == "segment" else item.cumulative_pct, 2)
        if value > limit.value:
            out.append(
                Finding(
                    rule_id="AG-VD-001",
                    severity="error",
                    element_id=item.id,
                    value=value,
                    limit=limit.value,
                    unit="%",
                    source=f"{limit.source}; formula: {vd.formula_source}",
                    verified=limit.verified and vd.formula_verified and pack_verified,
                    limit_origin=_origin(spec, f"voltage_drop_pct.{key}"),
                )
            )
    return out


def _profile_ref(name: str) -> ProfileRef:
    prof = load_profile(name)
    verified, total = prof.counts()
    h = prof.header
    return ProfileRef(name=h.name, version=h.version, status=h.status, rules_verified=verified, rules_total=total)


def run_checks(spec: Spec, calc: CalcResult) -> Report:
    findings = _empty_panels(spec)
    skipped: list[Skipped] = []
    limit = spec.limits.phase_imbalance_pct
    if limit is None:
        skipped.append(Skipped(rule_id="AG-BAL-001", reason="no-limit"))
    else:
        for p in calc.panels.values():
            if p.imbalance_pct is not None and round(p.imbalance_pct, 2) > limit.value:
                findings.append(
                    Finding(
                        rule_id="AG-BAL-001",
                        severity="warning",
                        element_id=p.id,
                        value=round(p.imbalance_pct, 2),
                        limit=limit.value,
                        unit="%",
                        source=limit.source,
                        verified=limit.verified,
                        limit_origin=_origin(spec, "phase_imbalance_pct"),
                    )
                )
    findings += _selection(spec, calc, skipped)
    findings += _voltage_drop(spec, calc, skipped)
    findings += _title_block(spec)
    findings += _compensation(spec, calc, skipped)
    findings += _earthing(spec, calc, skipped)
    findings += _lighting(spec, calc)
    findings += _lightning(spec, calc)
    findings += _enclosures(spec, calc)
    findings += _main_devices(calc)
    findings += _short_circuit(calc)
    findings += _selectivity(spec, calc, skipped)
    findings += _generator(calc, skipped)
    findings += _weak_current(calc)
    findings += _transformer(spec, calc, skipped)
    findings += _plumbing(calc)
    if spec.project.data_pack is None:
        skipped += _without_pack(spec)
    found = {(f.rule_id, f.element_id) for f in findings}
    findings += [
        f for f in _rows(spec, calc) if not any((r, f.element_id) in found for r in ("AG-ENC-002", "AG-ENC-003"))
    ]
    findings = sort_findings(findings)
    pack_ref = None
    if spec.project.data_pack is not None:
        pack = load_pack(spec.project.data_pack)
        pack_ref = PackRef(name=pack.header.name, version=pack.header.version, status=pack.status())
    return Report(
        data_pack=pack_ref,
        spec_hash=spec_hash(spec),
        project=spec.project.name,
        profile=spec.project.profile,
        rule_profile=_profile_ref(spec.project.profile),
        findings=findings,
        not_calculated=calc.voltage_drop.not_calculated if calc.voltage_drop is not None else [],
        skipped=skipped,
    )
