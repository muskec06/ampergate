# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Finding and Report models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

Severity = Literal["error", "warning", "info"]
SEVERITY_ORDER: dict[str, int] = {"error": 0, "warning": 1, "info": 2}


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Finding(_Model):
    """One checked result. Text comes from i18n key `rule.<rule_id>` at render time.
    `limit_origin`: the limit came from the rule profile, the spec, or is built in (structural)."""

    rule_id: str
    severity: Severity
    element_id: str
    value: float | None
    limit: float | None
    unit: str | None
    source: str
    verified: bool
    limit_origin: Literal["builtin", "profile", "spec"] = "builtin"


class Skipped(_Model):
    """A check that did not run; `reason` is an i18n key under `skip.`."""

    rule_id: str
    reason: str


class PackRef(_Model):
    """The data pack used, with its provenance status (illustrative / unverified / verified)."""

    name: str
    version: str
    status: Literal["illustrative", "unverified", "verified"]


class ProfileRef(_Model):
    """The rule profile used, with how many of its rules are verified."""

    name: str
    version: str
    status: Literal["illustrative", "draft", "verified"]
    rules_verified: int
    rules_total: int


class Report(_Model):
    spec_hash: str
    project: str
    profile: str
    data_pack: PackRef | None = None
    rule_profile: ProfileRef | None = None
    findings: list[Finding]
    skipped: list[Skipped]
    not_calculated: list[str] = []

    def counts(self) -> dict[str, int]:
        out = dict.fromkeys(SEVERITY_ORDER, 0)
        for f in self.findings:
            out[f.severity] += 1
        return out

    def exit_code(self) -> int:
        """0 without errors, 1 with errors (2 is used when the check could not run)."""
        return 1 if self.counts()["error"] else 0


def sort_findings(findings: list[Finding]) -> list[Finding]:
    """Fixed order: severity, rule id, element id."""
    return sorted(findings, key=lambda f: (SEVERITY_ORDER[f.severity], f.rule_id, f.element_id))
