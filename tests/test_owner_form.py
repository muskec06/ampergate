# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

from pathlib import Path
from typing import Any, get_args

import yaml

from ampergate.rules.model import UNITS, Check, Kind

FORM = Path(__file__).parent.parent / "docs" / "owner" / "tr-interior-limits.yaml"


def test_owner_form_covers_every_check_and_kind() -> None:
    data: dict[str, Any] = yaml.safe_load(FORM.read_text(encoding="utf-8"))
    rules: list[dict[str, Any]] = data["rules"]
    keys = {(r["check"], r.get("applies_to")) for r in rules}
    for check in get_args(Check):
        assert any(k[0] == check for k in keys), check
    for kind in get_args(Kind):
        assert ("voltage_drop_pct", kind) in keys
        if kind != "final":
            assert ("min_cross_section_mm2", kind) in keys
    assert len({r["id"] for r in rules}) == len(rules)
    for r in rules:
        assert r.get("unit") == UNITS[r["check"]] or r["check"] == "cable_breaker_coordination"
        assert "source" in r
