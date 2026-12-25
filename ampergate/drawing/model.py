# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""AGD ("ampergate drawing") model: one sheet, a symbol table and a flat item list.

Coordinates in mm, origin bottom-left, y up, rounded to 0.01 mm on validation.
Items carry `ref` (spec element id, or "sheet") and `role`; no colours, layers or fonts.
"""

from __future__ import annotations

from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from ampergate.i18n import LANGUAGES, strings

FORMAT = "agd"
VERSION = 1
SHEET_REF = "sheet"

# What an item is, in drawing order (later roles on top): zone = background area (filled), grid =
# reference line (storey line), bus = busbar, node = connection point (filled), heading / label /
# note = text ranks. How a role looks is renderer style only (render/style.yaml, D-099).
Role = Literal["zone", "grid", "frame", "table", "device", "wire", "bus", "node", "label", "heading", "note"]
ROLE_ORDER: tuple[Role, ...] = (
    "zone",
    "grid",
    "frame",
    "table",
    "device",
    "wire",
    "bus",
    "node",
    "label",
    "heading",
    "note",
)


def _r2(value: float) -> float:
    out = round(value, 2)
    return 0.0 if out == 0 else out


Mm = Annotated[float, AfterValidator(_r2)]
PositiveMm = Annotated[float, Field(gt=0), AfterValidator(_r2)]
Point = tuple[Mm, Mm]
Ref = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]*$")]


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class TextContent(_M):
    """Either an i18n key with arguments (chosen language at render time) or literal spec data."""

    key: str | None = None
    args: dict[str, str | int] = {}
    literal: str | None = None

    @model_validator(mode="after")
    def _one(self) -> Self:
        if (self.key is None) == (self.literal is None):
            raise ValueError("text needs exactly one of key or literal")
        if self.literal is not None and self.args:
            raise ValueError("literal text takes no args")
        if self.key is not None:
            for lang in LANGUAGES:
                if self.key not in strings(lang):
                    raise ValueError(f"unknown i18n key '{self.key}' ({lang})")
        return self


# Shapes (used in items and in symbol definitions).
class LineShape(_M):
    type: Literal["line"] = "line"
    x1: Mm
    y1: Mm
    x2: Mm
    y2: Mm


class PolylineShape(_M):
    type: Literal["polyline"] = "polyline"
    points: Annotated[list[Point], Field(min_length=2)]
    closed: bool = False


class RectShape(_M):
    type: Literal["rect"] = "rect"
    x: Mm
    y: Mm
    w: PositiveMm
    h: PositiveMm


class CircleShape(_M):
    type: Literal["circle"] = "circle"
    cx: Mm
    cy: Mm
    r: PositiveMm


class ArcShape(_M):
    """Counter-clockwise from start_deg to end_deg."""

    type: Literal["arc"] = "arc"
    cx: Mm
    cy: Mm
    r: PositiveMm
    start_deg: Mm
    end_deg: Mm


Shape = Annotated[LineShape | PolylineShape | RectShape | CircleShape | ArcShape, Field(discriminator="type")]


class _Item(_M):
    ref: Ref
    role: Role


class Line(_Item, LineShape):
    pass


class Polyline(_Item, PolylineShape):
    pass


class Rect(_Item, RectShape):
    pass


class Circle(_Item, CircleShape):
    pass


class Arc(_Item, ArcShape):
    pass


Anchor = Literal["bl", "bc", "br", "ml", "mc", "mr", "tl", "tc", "tr"]


class Text(_Item):
    """Text fitted by the renderer into the reserved box (box_w x height) placed at x, y by anchor."""

    type: Literal["text"] = "text"
    x: Mm
    y: Mm
    anchor: Anchor = "bl"
    height: PositiveMm
    box_w: PositiveMm
    rotation: Literal[0, 90] = 0
    lines: Annotated[int, Field(ge=1)] = 1
    """Lines reserved below each other (textwidth.LINE_PITCH); more than one only from the top (`t.`), upright."""
    content: TextContent

    @model_validator(mode="after")
    def _upright(self) -> Self:
        if self.lines > 1 and (self.rotation != 0 or self.anchor[0] != "t"):
            raise ValueError("a text of several lines needs a top anchor and no rotation")
        return self


class SymbolRef(_Item):
    type: Literal["symbol"] = "symbol"
    name: str
    x: Mm
    y: Mm
    rotation: Literal[0, 90, 180, 270] = 0


class Column(_M):
    width: PositiveMm
    header: TextContent
    align: Literal["l", "r"] = "l"


class Table(_Item):
    """Top-left corner at x, y; rows go down."""

    type: Literal["table"] = "table"
    x: Mm
    y: Mm
    row_height: PositiveMm
    text_height: PositiveMm
    columns: Annotated[list[Column], Field(min_length=1)]
    rows: list[list[TextContent]]
    strong: list[int] = []
    """Row numbers (from 0) set in bold on a tint, e.g. a panel above its circuits."""

    @model_validator(mode="after")
    def _cells(self) -> Self:
        if any(not 0 <= n < len(self.rows) for n in self.strong):
            raise ValueError("strong names a row the table does not have")
        for n, row in enumerate(self.rows):
            if len(row) != len(self.columns):
                raise ValueError(f"row {n} has {len(row)} cells, expected {len(self.columns)}")
        return self


Item = Annotated[Line | Polyline | Rect | Circle | Arc | Text | SymbolRef | Table, Field(discriminator="type")]


class SymbolDef(_M):
    """A symbol in local coordinates; `ports` are connection points."""

    shapes: Annotated[list[Shape], Field(min_length=1)]
    ports: dict[str, Point] = {}


class Sheet(_M):
    width: PositiveMm
    height: PositiveMm
    title: dict[str, TextContent] = {}


class Drawing(_M):
    format: Literal["agd"] = FORMAT
    version: Literal[1] = VERSION
    spec_hash: str | None = None
    sheet: Sheet
    symbols: dict[str, SymbolDef] = {}
    items: list[Item]

    @model_validator(mode="after")
    def _symbols(self) -> Self:
        for item in self.items:
            if isinstance(item, SymbolRef) and item.name not in self.symbols:
                raise ValueError(f"item {item.ref}: unknown symbol '{item.name}'")
        return self
