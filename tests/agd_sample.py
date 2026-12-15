# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Hand-built sample drawing: one panel, two circuits (exercises every item type)."""

from __future__ import annotations

from ampergate.drawing import Drawing, TextContent, symbols
from ampergate.drawing.model import Arc, Circle, Column, Line, Polyline, Rect, Sheet, SymbolRef, Table, Text
from ampergate.drawing.textwidth import box_width


def sample() -> Drawing:
    title = TextContent(key="drawing.title.riser")
    return Drawing(
        spec_hash="0" * 64,
        sheet=Sheet(width=210, height=148, title={"drawing": title, "project": TextContent(literal="Sample")}),
        symbols=symbols("panel", "breaker", "load"),
        items=[
            Rect(ref="sheet", role="frame", x=5, y=5, w=200, h=138),
            Text(
                ref="sheet",
                role="label",
                x=10,
                y=135,
                anchor="tl",
                height=3.5,
                box_w=box_width("drawing.title.riser", 3.5),
                content=title,
            ),
            SymbolRef(ref="p1", role="device", name="panel", x=60, y=100),
            Text(
                ref="p1",
                role="label",
                x=72,
                y=106,
                anchor="ml",
                height=2.5,
                box_w=20,
                content=TextContent(literal="P1"),
            ),
            Line(ref="p1", role="wire", x1=40, y1=100, x2=80, y2=100),
            *(
                item
                for n, x in ((1, 40), (2, 80))
                for item in (
                    Line(ref=f"p1-c{n}", role="wire", x1=x, y1=100, x2=x, y2=90),
                    SymbolRef(ref=f"p1-c{n}", role="device", name="breaker", x=x, y=80),
                    SymbolRef(ref=f"p1-c{n}", role="device", name="load", x=x, y=80),
                    Text(
                        ref=f"p1-c{n}",
                        role="label",
                        x=x + 3,
                        y=70,
                        height=2.5,
                        box_w=box_width("label.circuit.power", 2.5, power=1000 * n),
                        content=TextContent(key="label.circuit.power", args={"power": 1000 * n}),
                    ),
                )
            ),
            Text(
                ref="p1",
                role="label",
                x=30,
                y=20,
                anchor="bl",
                height=2.5,
                box_w=40,
                rotation=90,
                content=TextContent(literal="Çağrı ışığı ölçü İŞ ünitesi"),
            ),
            Polyline(ref="p1", role="wire", points=[(40, 100), (40, 110), (80, 110)], closed=False),
            Circle(ref="p1", role="device", cx=100, cy=100, r=1.004),
            Arc(ref="p1", role="device", cx=110, cy=100, r=2, start_deg=0, end_deg=180),
            Table(
                ref="p1",
                role="table",
                x=120,
                y=60,
                row_height=6,
                text_height=2.5,
                columns=[
                    Column(width=25, header=TextContent(key="table.col.circuit")),
                    Column(width=25, header=TextContent(key="table.col.power")),
                ],
                rows=[
                    [TextContent(literal="p1-c1"), TextContent(literal="1000")],
                    [TextContent(literal="p1-c2"), TextContent(literal="2000")],
                ],
            ),
        ],
    )
