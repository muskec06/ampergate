# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Checks. Phase 0 has two structural checks; the rule engine comes in phase 2."""

from ampergate.rules.builtin import canonical_json, run_checks, spec_hash

__all__ = ["canonical_json", "run_checks", "spec_hash"]
