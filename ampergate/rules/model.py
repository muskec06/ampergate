# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Rule profile model (docs/rules.md).

A profile is a folder under rules/ with profile.yaml (header) and rule files. Each rule sets
the limit of one built-in check, with its source and verified flag. The comparison itself is
code (ampergate/rules/builtin.py); the value, the element kind it applies to and the source are data.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ampergate.i18n.errors import fail
from ampergate.spec.model import DemandMethod

Check = Literal[
    "phase_imbalance_pct",
    "cable_breaker_coordination",
    "min_cross_section_mm2",
    "voltage_drop_pct",
    "reactive_ratio_pct",
    "earth_resistance_ohm",
    "panel_spare_pct",
    "selectivity_ratio",
    "transformer_loading_pct",
]
Kind = Literal["feeder", "lighting", "socket", "fixed-load", "motor", "final"]

UNITS: dict[str, str | None] = {
    "phase_imbalance_pct": "%",
    "cable_breaker_coordination": None,
    "min_cross_section_mm2": "mm2",
    "voltage_drop_pct": "%",
    "reactive_ratio_pct": "%",
    "earth_resistance_ohm": "ohm",
    "panel_spare_pct": "%",
    "selectivity_ratio": None,
    "transformer_loading_pct": "%",
}


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class ProfileHeader(_M):
    """profile.yaml: what the profile is, which rule files it reads and its default data pack."""

    name: Annotated[str, Field(min_length=1)]
    version: Annotated[str, Field(min_length=1)]
    description: Annotated[str, Field(min_length=1)]
    status: Literal["illustrative", "draft", "verified"]
    data_pack: str | None = None
    rule_files: list[str] = []


class Rule(_M):
    """One limit: `check` names the built-in check, `applies_to` the element kind (per-kind checks)."""

    id: Annotated[str, Field(min_length=1)]
    check: Check
    applies_to: Kind | None = None
    value: float | None = None
    unit: str | None = None
    scope: Literal["segment", "cumulative"] | None = None
    min_va: Annotated[float, Field(ge=0)] | None = None
    source: Annotated[str, Field(min_length=1)]
    verified: bool = False
    note: str | None = None  # what is still to confirm, how the value was read or interpreted

    @model_validator(mode="after")
    def _shape(self) -> Rule:
        def need(present: bool, wanted: bool, name: str) -> None:
            if present != wanted:
                raise fail("rule_field_required" if wanted else "rule_field_not_allowed", check=self.check, field=name)

        per_kind = self.check in ("min_cross_section_mm2", "voltage_drop_pct")
        need(self.applies_to is not None, per_kind, "applies_to")
        if self.check == "min_cross_section_mm2" and self.applies_to == "final":
            raise fail("rule_field_not_allowed", check=self.check, field="applies_to 'final'")
        need(self.value is not None, self.check != "cable_breaker_coordination", "value")
        if self.unit != UNITS[self.check]:
            raise fail("rule_unit", check=self.check, unit=repr(UNITS[self.check]))
        need(self.scope is not None, self.check == "voltage_drop_pct", "scope")
        need(self.min_va is not None, self.check == "reactive_ratio_pct", "min_va")
        return self

    @property
    def key(self) -> str:
        """Limit key: the check name, plus `.kind` for per-kind checks (e.g. voltage_drop_pct.final)."""
        if self.min_va is not None:
            return f"{self.check}.{self.min_va:g}"
        return self.check if self.applies_to is None else f"{self.check}.{self.applies_to}"


class RuleFile(_M):
    rules: list[Rule] = []
    demand_methods: list[DemandMethod] = []


class Profile(_M):
    header: ProfileHeader
    rules: list[Rule]
    demand_methods: list[DemandMethod] = []

    def counts(self) -> tuple[int, int]:
        """(verified, total) over limit rules and demand methods."""
        items = [r.verified for r in self.rules] + [m.verified for m in self.demand_methods]
        return sum(items), len(items)
