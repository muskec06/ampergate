# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Spec: model, loader, template expansion."""

from ampergate.spec.expand import SpecError, expand
from ampergate.spec.load import load_spec, parse_spec
from ampergate.spec.model import Circuit, Panel, Spec, SpecFile

__all__ = ["Circuit", "Panel", "Spec", "SpecError", "SpecFile", "expand", "load_spec", "parse_spec"]
