# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Built-in structural checks. They hold no regulation value: limits come from the spec.

- AG-SPEC-001 (warning): a panel with no circuits, no declared power and no child panels.
- AG-BAL-001 (warning): three-phase panel imbalance above `limits.phase_imbalance_pct`
  (imbalance as defined in ampergate/calc/load.py). Not checked when the limit is absent.
"""

from __future__ import annotations

import hashlib
import json

from ampergate.calc.load import CalcResult
from ampergate.data import load_pack
from ampergate.report.model import Finding, PackRef, Report, Skipped, sort_findings
from ampergate.spec.model import Spec

STRUCTURAL_SOURCE = "ampergate structural check (no regulation value)"


def spec_hash(spec: Spec) -> str:
    """SHA-256 of the expanded spec as canonical JSON."""
    text = json.dumps(spec.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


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
                    )
                )
    pack_ref = None
    if spec.project.data_pack is not None:
        pack = load_pack(spec.project.data_pack)
        pack_ref = PackRef(name=pack.header.name, version=pack.header.version, status=pack.status())
    return Report(
        data_pack=pack_ref,
        spec_hash=spec_hash(spec),
        project=spec.project.name,
        profile=spec.project.profile,
        findings=sort_findings(findings),
        skipped=skipped,
    )
