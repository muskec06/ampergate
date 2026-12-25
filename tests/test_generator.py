# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Generator sizing (phase 10)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from ampergate.data import load_pack
from ampergate.i18n.errors import AgError
from ampergate.spec import load_spec
from ampergate.spec.load import parse_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def test_example_generator_section() -> None:
    gen = load_spec(EXAMPLE).generator
    assert gen is not None and gen.panels == ["common"] and gen.derating is not None
    assert not gen.derating.verified


def test_pack_generators() -> None:
    sets = load_pack("illustrative").generator_sets
    assert sorted(s.rated_kva for s in sets.values()) == [20, 33, 66, 110]
    assert all(s.source and not s.verified for s in sets.values())


@pytest.mark.parametrize(
    ("generator", "code"),
    [
        ({"id": "gen", "panels": ["nowhere"]}, "nowhere"),
        ({"id": "gen", "circuits": ["main-x"]}, "main-x"),
        ({"id": "main", "panels": ["common"]}, "main"),
    ],
)
def test_generator_references_checked(generator: dict[str, object], code: str) -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["generator"] = generator
    with pytest.raises(AgError) as err:
        parse_spec(data)
    assert code in str(err.value.lines)
