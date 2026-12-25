# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Plumbing risers (phase 13)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from ampergate.data import load_pack
from ampergate.i18n.errors import AgError
from ampergate.spec import load_spec
from ampergate.spec.load import parse_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def _data() -> dict[str, object]:
    return yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))


def test_expansion() -> None:
    spec = load_spec(EXAMPLE)
    cw, dr = spec.plumbing
    assert cw.head == "main" and len(cw.fixtures) == 11 and cw.fixtures["common"] == {"basin": 1}
    assert len(dr.fixtures) == 10 and "common" not in dr.fixtures


def test_unknown_fixture_rejected() -> None:
    data = _data()
    data["plumbing"]["risers"][0]["fixtures"]["common"] = {"bidet-x": 1}  # type: ignore[index]
    with pytest.raises(AgError) as err:
        parse_spec(data)
    assert "bidet-x" in str(err.value.lines)


def test_unknown_key_and_duplicate_id() -> None:
    data = _data()
    data["plumbing"]["risers"][0]["fixtures"]["nowhere"] = {"wc": 1}  # type: ignore[index]
    data["plumbing"]["risers"][1]["id"] = "tv"  # type: ignore[index]
    with pytest.raises(AgError) as err:
        parse_spec(data)
    text = str(err.value.lines)
    assert "nowhere" in text and "tv" in text


def test_pack_steps_rise() -> None:
    pack = load_pack("illustrative")
    assert pack.plumbing is not None
    steps = pack.plumbing.pipe_steps["supply"]
    assert [s.max_units for s in steps] == sorted(s.max_units for s in steps)
