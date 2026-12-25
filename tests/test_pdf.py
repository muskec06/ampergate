# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""AGD -> PDF renderer (phase 14)."""

from __future__ import annotations

import re
from pathlib import Path

from typer.testing import CliRunner

from ampergate.calc import calculate
from ampergate.cli import app
from ampergate.drawing.model import Drawing, Sheet, Text, TextContent
from ampergate.layout.riser import layout_riser
from ampergate.render.pdf import render_pdf, render_pdf_pages
from ampergate.spec import load_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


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


def test_turkish_and_symbol_glyphs() -> None:
    text = Text(
        ref="t",
        role="label",
        x=10,
        y=10,
        height=3,
        box_w=200,
        content=TextContent(literal="Ğğİış ΣΔ√ (x)"),
    )
    pdf = render_pdf(Drawing(sheet=Sheet(width=100, height=50), items=[text]))
    assert b"/Differences [129 /Gbreve 141 /gbreve 143 /Idotaccent 144 /dotlessi 157 /Scedilla 158 /scedilla]" in pdf
    assert b"/F1 3 Tf (\\201\\215\\217\\220\\236 ) Tj /F2 3 Tf (SD\\326) Tj /F1 3 Tf ( \\(x\\)) Tj" in pdf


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
