# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

import json
import random
from collections.abc import Callable
from pathlib import Path
from typing import Any, get_args

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from ampergate.cli import app
from ampergate.drawing import TextContent, describe, dump_agd, parse_agd, read_agd, write_agd
from ampergate.drawing.io import symbol_library
from ampergate.drawing.model import Circle, Drawing
from ampergate.drawing.textwidth import box_width, text_width
from ampergate.i18n import strings, t
from ampergate.spec.model import WeakKind
from tests.agd_sample import sample

ROOT = Path(__file__).parent.parent
GOLDEN = ROOT / "tests" / "golden" / "sample.agd.json"
EXAMPLE = ROOT / "examples" / "apartment-block.yaml"


def test_round_trip_byte_identical(tmp_path: Path) -> None:
    text = dump_agd(sample())
    assert text == GOLDEN.read_text(encoding="utf-8")
    path = tmp_path / "s.agd.json"
    write_agd(sample(), path)
    again = read_agd(path)
    assert dump_agd(again) == text
    assert again == parse_agd(text)


def test_item_order_independent() -> None:
    d = sample()
    items = list(d.items)
    random.Random(7).shuffle(items)
    assert dump_agd(d.model_copy(update={"items": items})) == dump_agd(d)


def test_rounding() -> None:
    c = Circle(ref="p1", role="device", cx=-0.001, cy=1.23456, r=1.004)
    assert (c.cx, c.cy, c.r) == (0.0, 1.23, 1.0)


def raw() -> dict[str, Any]:
    return json.loads(dump_agd(sample()))


def bad(mutate: Mutation) -> str:
    data = raw()
    mutate(data)
    with pytest.raises(ValidationError) as info:
        Drawing.model_validate(data)
    return str(info.value)


def item_of(data: dict[str, Any], type_: str) -> dict[str, Any]:
    return next(i for i in data["items"] if i["type"] == type_)


def key_text(d: dict[str, Any]) -> dict[str, Any]:
    return next(i["content"] for i in d["items"] if i["type"] == "text" and i["content"].get("key"))


Mutation = Callable[[dict[str, Any]], object]
CASES: list[tuple[Mutation, str]] = [
    (lambda d: item_of(d, "symbol").update(name="nope"), "unknown symbol 'nope'"),
    (lambda d: key_text(d).update(literal="x"), "exactly one of key or literal"),
    (lambda d: key_text(d).update(key="no.such.key"), "unknown i18n key"),
    (lambda d: item_of(d, "table")["rows"][0].pop(), "row 0 has 1 cells, expected 2"),
    (lambda d: item_of(d, "rect").update(w=-1), "greater than 0"),
    (lambda d: item_of(d, "rect").update(role="colour"), "Input should be 'zone'"),
    (lambda d: item_of(d, "rect").update(ref="P 1"), "String should match pattern"),
    (lambda d: item_of(d, "rect").update(layer="0"), "Extra inputs are not permitted"),
    (lambda d: d.update(version=2), "Input should be 1"),
]


@pytest.mark.parametrize(("mutate", "expected"), CASES)
def test_validation_errors(mutate: Mutation, expected: str) -> None:
    assert expected in bad(mutate)


def test_literal_takes_no_args() -> None:
    with pytest.raises(ValidationError, match="literal text takes no args"):
        TextContent(literal="x", args={"a": "b"})


def test_symbol_library() -> None:
    """Every symbol has a legend text, every weak-current kind and plumbing service its symbol."""
    library = set(symbol_library())
    for lang in ("en", "tr"):
        assert not [n for n in library if f"legend.{n}" not in strings(lang)]
    assert {f"wc-{kind}" for kind in get_args(WeakKind)} <= library
    assert {"pl-supply", "pl-drainage", "pl-head", "wc-head", "branch-box"} <= library


def test_text_width() -> None:
    """'Ii' at 10 mm: upper I is narrow (0.3), lower i narrow (0.3) -> 6 mm. 'MM' -> 2 * 0.9 * 10 = 18 mm."""
    assert text_width("Ii", 10) == pytest.approx(6.0)
    assert text_width("MM", 10) == pytest.approx(18.0)
    w = box_width("drawing.title.riser", 3.5)
    assert w >= max(text_width(t("drawing.title.riser", lang), 3.5) for lang in ("en", "tr"))


def test_describe() -> None:
    text = describe(sample(), {"p1", "p1-c1"})
    assert "by symbol: breaker 2, load 2, panel 1" in text
    assert "refs not in spec: p1-c2" in text
    assert "inside sheet: yes" in text
    assert len(text.splitlines()) <= 40


def test_describe_overflow() -> None:
    d = sample()
    items = [
        i.model_copy(update={"box_w": 1.0}) if i.type == "text" and i.content.literal == "P1" else i for i in d.items
    ]
    assert "text over box: p1 (" in describe(d.model_copy(update={"items": items}))


def test_cli_describe(tmp_path: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["describe", str(GOLDEN), "--spec", str(EXAMPLE)])
    assert result.exit_code == 0, result.output
    assert "refs not in spec: p1, p1-c1, p1-c2" in result.output
    broken = tmp_path / "b.agd.json"
    broken.write_text("{}", encoding="utf-8")
    assert runner.invoke(app, ["describe", str(broken)]).exit_code == 2


def test_doc_example_parses() -> None:
    text = (ROOT / "docs" / "agd.md").read_text(encoding="utf-8")
    block = text.split("```json\n", 1)[1].split("```", 1)[0]
    d = parse_agd(block)
    assert [i.type for i in d.items] == ["rect", "symbol", "text"]
