# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Parts shared by the diagram layouts: measured labels, a canvas that collects items, storey
bands and the last step that adds the frame and the title block."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from ampergate.drawing.io import symbols
from ampergate.drawing.model import (
    Circle,
    Drawing,
    Item,
    Line,
    Polyline,
    Rect,
    Role,
    Sheet,
    SymbolRef,
    Text,
    TextContent,
)
from ampergate.drawing.textwidth import block_h, box_width, text_width, wrap
from ampergate.i18n import LANGUAGES, t
from ampergate.layout.template import BOLD, load_template, title_block
from ampergate.rules.builtin import spec_hash
from ampergate.spec.model import Level, Spec

LINE_GAP = 1.4  # between a wire and its text, and between text lines


def num(value: float, decimals: int = 2) -> str:
    """Fixed decimals for labels (layout formats numbers; AGD args are strings)."""
    return f"{value:.{decimals}f}"


@dataclass(frozen=True)
class Label:
    """Text with its reserved box."""

    content: TextContent
    width: float
    height: float
    role: Role = "label"
    lines: int = 1

    @property
    def block(self) -> float:
        return block_h(self.lines, self.height)


def key_label(key: str, height: float, role: Role = "label", **args: str) -> Label:
    w = box_width(key, height, **args)
    w = round(w * BOLD, 2) if role == "heading" else w
    return Label(TextContent(key=key, args=dict(args)), w, height, role)


def literal_label(text: str, height: float, role: Role = "label") -> Label:
    wide = BOLD if role == "heading" else 1.0
    w = -(-round(text_width(text, height) * wide * 100, 6) // 1) / 100
    return Label(TextContent(literal=text), max(w, 0.01), height, role)


def wrapped(lb: Label, width: float) -> Label:
    """The label broken into lines of at most `width`; the language that needs most lines counts."""
    if lb.width <= width:
        return lb
    key = lb.content.key
    assert key is not None
    values = [t(key, lang, **lb.content.args) for lang in LANGUAGES]
    return replace(lb, width=width, lines=max(len(wrap(v, lb.height, width)) for v in values))


def widest(labels: list[Label]) -> float:
    return max((lb.width for lb in labels), default=0.0)


@dataclass
class Canvas:
    items: list[Item] = field(default_factory=lambda: list[Item]())

    def text(self, ref: str, x: float, y: float, lb: Label, anchor: str = "bl", rotation: int = 0) -> None:
        data = {"ref": ref, "role": lb.role, "x": x, "y": y, "anchor": anchor, "rotation": rotation}
        self.items.append(
            Text.model_validate(
                {**data, "height": lb.height, "box_w": lb.width, "content": lb.content, "lines": lb.lines}
            )
        )

    def stack(self, ref: str, x: float, y: float, above: list[Label], below: list[Label], align: str) -> None:
        """Texts on both sides of the axis y, the nearest first; align is l, c or r."""
        up, dn = y + LINE_GAP, y - LINE_GAP
        for lb in above:
            self.text(ref, x, up, lb, "b" + align)
            up += lb.height + LINE_GAP
        for lb in below:
            self.text(ref, x, dn, lb, "t" + align)
            dn -= lb.height + LINE_GAP

    def wire(self, ref: str, *pts: tuple[float, float], role: Role = "wire") -> None:
        path = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
        if len(path) == 2:
            (x1, y1), (x2, y2) = path
            self.items.append(Line(ref=ref, role=role, x1=x1, y1=y1, x2=x2, y2=y2))
        elif len(path) > 2:
            self.items.append(Polyline(ref=ref, role=role, points=path))

    def node(self, ref: str, x: float, y: float) -> None:
        self.items.append(Circle(ref=ref, role="node", cx=x, cy=y, r=0.9))

    def symbol(self, ref: str, name: str, x: float, y: float, rotation: int = 0) -> None:
        data = {"ref": ref, "role": "device", "name": name, "x": x, "y": y, "rotation": rotation}
        self.items.append(SymbolRef.model_validate(data))


def storey_bands(
    canvas: Canvas,
    levels: list[Level],
    base: list[float],
    span: tuple[float, float],
    text_x: float,
    text_w: float,
    heading: float,
    note: float,
) -> None:
    """Alternating bands, storey lines, names and elevations. `base` holds the y of every storey
    line, one more than there are levels; `span` is the x range."""
    x0, x1 = span
    for i, lv in enumerate(levels):
        if i % 2 == 0:
            canvas.items.append(Rect(ref="sheet", role="zone", x=x0, y=base[i], w=x1 - x0, h=base[i + 1] - base[i]))
        name = literal_label(lv.name, heading, "heading")
        canvas.text(
            "sheet", text_x, base[i] + 6.5, Label(name.content, min(name.width, text_w), name.height, "heading")
        )
        if lv.elevation_m is not None:
            sign = "±" if lv.elevation_m == 0 else "+" if lv.elevation_m > 0 else "\u2212"
            canvas.text("sheet", text_x, base[i] + 2, literal_label(f"{sign}{abs(lv.elevation_m):.2f} m", note, "note"))
    if levels:
        for y in base:
            canvas.items.append(Line(ref="sheet", role="grid", x1=x0, y1=y, x2=x1, y2=y))


def finish(
    spec: Spec,
    canvas: Canvas,
    size: tuple[float, float],
    name: TextContent,
    frame_inset: float,
    used_symbols: list[str],
    scale: TextContent | None = None,
    page: tuple[int, int] = (1, 1),
) -> Drawing:
    """The sheet with its frame and title block; not to scale unless `scale` is given."""
    width, height = size
    fi = frame_inset
    frame = Rect(ref="sheet", role="frame", x=fi, y=fi, w=width - 2 * fi, h=height - 2 * fi)
    filled = {
        "title": name,
        "scale": scale or TextContent(key="tb.scale.none"),
        "sheet": TextContent(key="tb.sheet_of", args={"page": str(page[0]), "pages": str(page[1])}),
    }
    digest = spec_hash(spec)
    block = title_block(spec, load_template(spec.project.template), (width - fi, fi), filled, digest[:12])
    title = {"drawing": name, "project": TextContent(literal=spec.project.name)}
    return Drawing(
        spec_hash=digest,
        sheet=Sheet(width=width, height=height, title=title),
        symbols=symbols(*used_symbols),
        items=[*canvas.items, frame, *block],
    )
