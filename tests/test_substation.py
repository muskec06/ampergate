# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""MV/LV substation (phase 12)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from ampergate.i18n.errors import AgError
from ampergate.spec import load_spec
from ampergate.spec.load import parse_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "substation-office.yaml"


def test_example_validates() -> None:
    spec = load_spec(EXAMPLE)
    assert spec.substation is not None and spec.substation.transformer.id == "tr1"
    assert [c.kind for c in spec.substation.mv_cells] == ["incoming", "metering", "transformer"]


def test_needs_transformer_source() -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["supply"]["source"] = {"kind": "network", "ik_ka": 10, "source": "t"}
    with pytest.raises(AgError) as err:
        parse_spec(data)
    assert "substation" in str(err.value.lines)


@pytest.mark.parametrize("cells", [[], [{"id": "a", "kind": "transformer", "label": "x"}] * 2])
def test_one_transformer_cell(cells: list[dict[str, str]]) -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["substation"]["mv_cells"] = cells
    with pytest.raises(AgError):
        parse_spec(data)


def test_duplicate_ids() -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["substation"]["transformer"]["id"] = "main"
    with pytest.raises(AgError) as err:
        parse_spec(data)
    assert "main" in str(err.value.lines)
