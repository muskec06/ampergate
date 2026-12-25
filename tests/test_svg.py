# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ampergate.cli import app
from ampergate.drawing import TextContent
from ampergate.drawing.model import ROLE_ORDER, Drawing, Sheet, Text
from ampergate.render import default_style, render_svg
from tests.agd_sample import sample

ROOT = Path(__file__).parent.parent
GOLDEN = ROOT / "tests" / "golden"
NS = "{http://www.w3.org/2000/svg}"


@pytest.mark.parametrize("lang", ["en", "tr"])
def test_golden_svg(lang: str) -> None:
    svg = render_svg(sample(), lang)
    assert svg == (GOLDEN / f"sample.{lang}.svg").read_text(encoding="utf-8")
    assert svg == render_svg(sample(), lang)


def test_every_item_once() -> None:
    d = sample()
    root = ET.fromstring(render_svg(d, "en").encode("utf-8"))
    tagged = [el for el in root.iter() if "data-ref" in el.attrib]
    assert len(tagged) == len(d.items)
    assert sorted(el.attrib["data-ref"] for el in tagged) == sorted(i.ref for i in d.items)


def test_language_and_turkish_characters() -> None:
    en, tr = render_svg(sample(), "en"), render_svg(sample(), "tr")
    assert "Riser diagram" in en and "Kolon şeması" in tr
    assert "Güç (W)" in tr
    assert "Çağrı ışığı ölçü İŞ ünitesi" in tr


def one_text(literal: str, box_w: float) -> Drawing:
    item = Text(ref="p1", role="label", x=10, y=10, height=2.5, box_w=box_w, content=TextContent(literal=literal))
    return Drawing(sheet=Sheet(width=100, height=50), items=[item])


def test_long_turkish_label_fitted() -> None:
    label = "Ortak alan aydınlatma ve şaft havalandırma panosu çıkışı"
    svg = render_svg(one_text(label, 30), "tr")
    m = re.search(r'textLength="([0-9.]+)" lengthAdjust="spacingAndGlyphs"', svg)
    assert m is not None and float(m.group(1)) == 30
    assert "textLength" not in render_svg(one_text("P1", 30), "tr")


def test_y_flip_and_anchor() -> None:
    """Sheet height 50, text box bottom y=10, baseline 0.2 x 2.5 = 0.5 above: SVG y = 50 - 10.5 = 39.5."""
    svg = render_svg(one_text("P1", 30), "en")
    assert 'x="10" y="39.5" font-size="2.5" text-anchor="start"' in svg


def test_style_has_every_role() -> None:
    assert set(default_style().roles) == set(ROLE_ORDER)


def test_cli_render(tmp_path: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(app, ["render", str(GOLDEN / "sample.agd.json"), "--lang", "tr", "--out", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert (tmp_path / "sample.tr.svg").read_bytes() == (GOLDEN / "sample.tr.svg").read_bytes()
    assert runner.invoke(app, ["render", str(GOLDEN / "sample.agd.json"), "--format", "png"]).exit_code == 2
    assert runner.invoke(app, ["render", str(GOLDEN / "sample.agd.json"), "--lang", "de"]).exit_code == 2


def test_table_alignment_and_strong_rows() -> None:
    """Numbers end at the right cell edge; the header and strong rows are bold in every format."""
    import io

    import ezdxf

    from ampergate.drawing.model import Column, Drawing, Sheet, Table, TextContent
    from ampergate.render.dxf import render_dxf

    def cell(text: str) -> TextContent:
        return TextContent(literal=text)

    table = Table(
        ref="t",
        role="table",
        x=10,
        y=50,
        row_height=6,
        text_height=2.5,
        columns=[Column(width=20, header=cell("id")), Column(width=20, header=cell("W"), align="r")],
        rows=[[cell("p"), cell("7")], [cell("c"), cell("8")]],
        strong=[0],
    )
    d = Drawing(sheet=Sheet(width=100, height=60), items=[table])
    svg = render_svg(d)
    assert svg.count('font-weight="700"') == 4 and svg.count('text-anchor="end"') == 3
    doc = ezdxf.read(io.StringIO(render_dxf(d)))  # pyright: ignore
    bold = {e.dxf.text for e in doc.modelspace().query("TEXT") if e.dxf.style == "AG-BOLD"}  # pyright: ignore
    assert bold == {"id", "W", "p", "7"}


def test_text_of_several_lines() -> None:
    """The same lines, one below the other, in every format; the reserved box holds them all."""
    from ampergate.drawing.describe import describe, item_box
    from ampergate.drawing.lines import single_lines
    from ampergate.drawing.model import Drawing, Sheet, Text, TextContent
    from ampergate.importer.dxf import read_dxf, round_trip_diff
    from ampergate.layout.parts import key_label, wrapped
    from ampergate.render.dxf import render_dxf

    value = "one two three four five six seven eight nine ten"
    content = TextContent(literal=value)
    text = Text(ref="t", role="note", x=5, y=50, anchor="tl", height=2, box_w=20, lines=4, content=content)
    lines = single_lines(text, value)
    assert " ".join(i.content.literal or "" for i in lines) == value and 1 < len(lines) <= 4
    d = Drawing(sheet=Sheet(width=100, height=60), items=[text])
    x0, y0, x1, y1 = item_box(text, d)
    for one in lines:
        a0, b0, a1, b1 = item_box(one, d)
        assert x0 <= a0 and y0 <= b0 and a1 <= x1 and b1 <= y1
    assert render_svg(d).count("<text") == len(lines)
    assert round_trip_diff(d, read_dxf(render_dxf(d)), "en") == []
    assert "text over box: none" in describe(d)
    short = Drawing(sheet=d.sheet, items=[text.model_copy(update={"lines": 2})])
    assert "text over box: none" not in describe(short)
    label = key_label("lps.legend.schematic", 2.2, "note")
    assert wrapped(label, label.width).lines == 1 and wrapped(label, label.width / 2).lines >= 2
