# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Weak-current risers (phase 11)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from ampergate.i18n.errors import AgError
from ampergate.spec import load_spec
from ampergate.spec.load import parse_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def test_expansion() -> None:
    """tv: 3 per flat (10 flats) + 1 in common; data: 2 per flat; head defaults to the root panel."""
    systems = {s.id: s for s in load_spec(EXAMPLE).weak_current}
    tv, data = systems["tv"], systems["data"]
    assert tv.head == "main" and data.head == "main"
    assert sum(tv.outlets.values()) == 31 and tv.outlets["common"] == 1 and tv.outlets["floor1-1"] == 3
    assert sum(data.outlets.values()) == 20 and "common" not in data.outlets


def test_panel_id_wins_over_template() -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["weak_current"]["systems"][1]["outlets"] = {"flat": 2, "floor1-1": 5}
    data_sys = parse_spec(data).weak_current[1]
    assert data_sys.outlets["floor1-1"] == 5 and data_sys.outlets["floor1-2"] == 2


@pytest.mark.parametrize(
    ("change", "text"),
    [
        ({"outlets": {"nowhere": 1}}, "nowhere"),
        ({"head": "common", "outlets": {"flat": 1}}, "common"),
        ({"id": "main"}, "main"),
        ({"head": "nowhere"}, "nowhere"),
    ],
)
def test_validation(change: dict[str, object], text: str) -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["weak_current"]["systems"][1].update(change)
    with pytest.raises(AgError) as err:
        parse_spec(data)
    assert text in str(err.value.lines)
