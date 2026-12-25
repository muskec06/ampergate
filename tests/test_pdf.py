# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""AGD -> PDF renderer (phase 14)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.drawing.model import Drawing, Sheet, Text, TextContent
from ampergate.layout.riser import layout_riser
from ampergate.render.pdf import missing_glyphs, render_pdf, render_pdf_pages
from ampergate.spec import load_spec

ROOT = Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "apartment-block.yaml"


def _riser() -> Drawing:
    spec = load_spec(EXAMPLE)
    return layout_riser(spec, calculate(spec))


def _xref_ok(pdf: bytes) -> bool:
    """Every xref offset points at its 'N 0 obj' header; startxref points at the table."""
    start = int(re.findall(rb"startxref\n(\d+)", pdf)[-1])
    assert pdf[start:].startswith(b"xref")
    count = int(re.match(rb"xref\n0 (\d+)", pdf[start:]).group(1))  # type: ignore[union-attr]
    offsets = re.findall(rb"(\d{10}) 00000 n ", pdf[start:])
    return len(offsets) == count - 1 and all(
        pdf[int(o) :].startswith(f"{i} 0 obj".encode()) for i, o in enumerate(offsets, start=1)
    )


def test_structure_and_determinism() -> None:
    d = _riser()
    a, b = render_pdf(d, "tr"), render_pdf(d, "tr")
    assert a == b and a.startswith(b"%PDF-1.4") and a.endswith(b"%%EOF\n")
    assert _xref_ok(a)
    assert b"/Count 1" in a and b"/CreationDate" not in a


def _one(literal: str, **kw: Any) -> Drawing:
    text = Text(ref="t", role="label", x=50, y=10, height=3, content=TextContent(literal=literal), **kw)
    return Drawing(sheet=Sheet(width=100, height=50), items=[text])


def test_font_embedded_and_covers_all_texts() -> None:
    pdf = render_pdf(_one("\u0394U", box_w=40))
    assert b"/FontFile2" in pdf and b"/ToUnicode" in pdf and b"/Identity-H" in pdf
    used: set[str] = set()
    for lang in ("en", "tr"):
        used |= set((ROOT / "ampergate" / "i18n" / f"{lang}.yaml").read_text(encoding="utf-8"))
    used -= {"\n"}
    assert missing_glyphs([_one("".join(sorted(used)), box_w=40)], "tr") == []
    assert missing_glyphs([_one("a \u2192 b", box_w=40)], "tr") == ["\u2192"]


def _placed(pdf: bytes) -> tuple[float, float, float]:
    """(x, Tz, text width in mm at 100 %) of the only text run."""
    m = re.search(rb"1 0 0 1 ([\d.]+) [\d.]+ Tm ([\d.]+) Tz /F1 ([\d.]+) Tf <([0-9A-F]+)>", pdf)
    widths = re.search(rb"/W \[0 \[([\d ]+)\]\]", pdf)
    assert m is not None and widths is not None
    w = [int(v) for v in widths.group(1).split()]
    gids = [int(m.group(4)[i : i + 4], 16) for i in range(0, len(m.group(4)), 4)]
    return float(m.group(1)), float(m.group(2)), sum(w[g] for g in gids) * float(m.group(3)) / 1000


def test_centred_and_squeezed_by_real_width() -> None:
    x, tz, w = _placed(render_pdf(_one("floor1-1 fixtures", box_w=40, anchor="bc")))
    assert tz == 100 and x + w / 2 == pytest.approx(50, abs=0.01)
    x, tz, w = _placed(render_pdf(_one("floor1-1 fixtures", box_w=10, anchor="bc")))
    assert w * tz / 100 == pytest.approx(10, abs=0.01) and x == pytest.approx(45, abs=0.01)


def test_pages_and_outline() -> None:
    d = _riser()
    pdf = render_pdf_pages([d, d], "en", outline=["E-01 One", "E-02 Two"])
    assert b"/Count 2" in pdf and b"/Outlines" in pdf and _xref_ok(pdf)


def test_cli_render_pdf(tmp_path: Path) -> None:
    res = CliRunner().invoke(app, ["riser", str(EXAMPLE), "--out", str(tmp_path)])
    assert res.exit_code == 0
    res = CliRunner().invoke(
        app, ["render", str(tmp_path / "riser.agd.json"), "--format", "pdf", "--lang", "tr", "--out", str(tmp_path)]
    )
    assert res.exit_code == 0, res.output
    assert (tmp_path / "riser.tr.pdf").read_bytes().startswith(b"%PDF-1.4")
