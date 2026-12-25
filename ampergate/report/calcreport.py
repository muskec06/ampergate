# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Calculation report (hesap raporu): cover data, checked findings, every table and the list of
sources with their verified flags. Format-free model; renderers live in ampergate/render.
"""

from __future__ import annotations

from typing import cast

from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.layout.tables import TableData, build_tables
from ampergate.layout.template import SPEC_FIELDS, spec_value
from ampergate.report.model import Report
from ampergate.rules.builtin import run_checks, spec_hash
from ampergate.spec.model import Spec


class SourceRef(BaseModel):
    """One cited source; `used_for` lists the spec paths, formulas and rules that rely on it."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    source: str
    verified: bool
    used_for: list[str]


class CoverField(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    field: str
    value: str | None


class CalcReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, arbitrary_types_allowed=True)
    spec_hash: str
    project: str
    cover: list[CoverField]
    checks: Report
    tables: list[TableData]
    sources: list[SourceRef]
    pending: list[str]


def _walk(node: object, path: str, out: dict[tuple[str, bool], set[str]]) -> None:
    """Collect every mapping with a `source` key (limits and demand methods) under `path`."""
    if isinstance(node, dict):
        mapping = cast(dict[str, object], node)
        src = mapping.get("source")
        if isinstance(src, str):
            out.setdefault((src, bool(mapping.get("verified", False))), set()).add(path)
        for k, v in mapping.items():
            _walk(v, f"{path}.{k}", out)
    elif isinstance(node, list):
        for i, v in enumerate(cast(list[object], node)):
            _walk(v, f"{path}[{i}]", out)


def collect_sources(spec: Spec, calc: CalcResult, checks: Report) -> list[SourceRef]:
    found: dict[tuple[str, bool], set[str]] = {}

    def add(source: str | None, verified: bool, used: str) -> None:
        if source:
            found.setdefault((source, verified), set()).add(used)

    _walk(spec.limits.model_dump(mode="json", exclude_none=True), "limits", found)
    for key, dm in spec.demand_methods.items():
        _walk(dm.model_dump(mode="json"), f"demand_methods.{key}", found)
    if spec.site.soil_resistivity is not None:
        soil = spec.site.soil_resistivity
        add(soil.source, soil.verified, "site.soil_resistivity")
    if spec.compensation is not None:
        add(spec.compensation.source, spec.compensation.verified, "compensation.target_power_factor")
    for r in spec.rooms:
        add(r.required_lux.source, r.required_lux.verified, f"rooms[{r.id}].required_lux")
        add(r.maintenance_factor.source, r.maintenance_factor.verified, f"rooms[{r.id}].maintenance_factor")
    if calc.compensation is not None:
        add(calc.compensation.formula_source, calc.compensation.formula_verified, "formula.compensation")
    if calc.earthing is not None:
        add(calc.earthing.formula_source, calc.earthing.formula_verified, "formula.earthing")
    if calc.lighting is not None:
        add(calc.lighting.formula_source, calc.lighting.formula_verified, "formula.lighting")
    src = spec.supply.source
    if src is not None:
        add(src.source, src.verified, "supply.source")
    if calc.short_circuit is not None:
        imp = calc.short_circuit.impedances
        add(imp.method_source, imp.method_verified, "formula.short_circuit")
    gen = spec.generator
    if gen is not None:
        for name in ("derating", "motor_start_multiple"):
            value = getattr(gen, name)
            if value is not None:
                add(value.source, value.verified, f"generator.{name}")
    for ws in spec.weak_current:
        if ws.outlet_allowance_m is not None:
            add(
                ws.outlet_allowance_m.source, ws.outlet_allowance_m.verified, f"weak_current.{ws.id}.outlet_allowance_m"
            )
    lp = spec.lightning
    if lp is not None:
        for name in ("max_mesh_m", "max_down_spacing_m", "min_down_conductors"):
            value = getattr(lp, name)
            add(value.source, value.verified, f"lightning.{name}")
    for f in checks.findings:
        add(f.source, f.verified, f.rule_id)
    return [
        SourceRef(source=src, verified=ver, used_for=sorted(used))
        for (src, ver), used in sorted(found.items(), key=lambda kv: (kv[0][1], kv[0][0]))
    ]


def build_report(spec: Spec, calc: CalcResult) -> CalcReport:
    checks = run_checks(spec, calc)
    pending = [] if calc.lightning is not None else ["report.pending.lightning"]
    return CalcReport(
        spec_hash=spec_hash(spec),
        project=spec.project.name,
        cover=[CoverField(field=f, value=spec_value(spec, f)) for f in SPEC_FIELDS],
        checks=checks,
        tables=build_tables(spec, calc),
        sources=collect_sources(spec, calc, checks),
        pending=pending,
    )
