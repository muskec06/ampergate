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

Check = Literal["phase_imbalance_pct", "cable_breaker_coordination", "min_cross_section_mm2", "voltage_drop_pct"]
Kind = Literal["feeder", "lighting", "socket", "fixed-load", "motor", "final"]

UNITS: dict[str, str | None] = {
    "phase_imbalance_pct": "%",
    "cable_breaker_coordination": None,
    "min_cross_section_mm2": "mm2",
    "voltage_drop_pct": "%",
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
    source: Annotated[str, Field(min_length=1)]
    verified: bool = False

    @model_validator(mode="after")
    def _shape(self) -> Rule:
        per_kind = self.check in ("min_cross_section_mm2", "voltage_drop_pct")
        if per_kind != (self.applies_to is not None):
            raise ValueError(f"{self.check}: applies_to is {'required' if per_kind else 'not allowed'}")
        if self.check == "min_cross_section_mm2" and self.applies_to == "final":
            raise ValueError("min_cross_section_mm2: applies_to 'final' is not allowed")
        has_value = self.check != "cable_breaker_coordination"
        if has_value != (self.value is not None):
            raise ValueError(f"{self.check}: value is {'required' if has_value else 'not allowed'}")
        if self.unit != UNITS[self.check]:
            raise ValueError(f"{self.check}: unit must be {UNITS[self.check]!r}")
        if (self.check == "voltage_drop_pct") != (self.scope is not None):
            raise ValueError(
                f"{self.check}: scope is {'required' if self.check == 'voltage_drop_pct' else 'not allowed'}"
            )
        return self

    @property
    def key(self) -> str:
        """Limit key: the check name, plus `.kind` for per-kind checks (e.g. voltage_drop_pct.final)."""
        return self.check if self.applies_to is None else f"{self.check}.{self.applies_to}"


class RuleFile(_M):
    rules: list[Rule]


class Profile(_M):
    header: ProfileHeader
    rules: list[Rule]

    def counts(self) -> tuple[int, int]:
        """(verified, total) rules."""
        return sum(r.verified for r in self.rules), len(self.rules)
