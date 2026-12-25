# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Drawing templates (layout/templates/<name>.yaml): sheet sizes, title block grid and the title
block fields a distribution company or regulation asks for, each with its source.

A field path is `project.name`, `document.<field>`, `document.designer.<field>` (spec data) or
`drawing.scale`, `drawing.sheet` (filled by layout). Captions are i18n keys `tb.<path>`. A required
spec field that is empty gives finding AG-TPL-001.

Title block from top to bottom (D-101): revision table (when the spec has revisions), logo box and
project name, the template's fields in cells, drawing title with scale and sheet number, then the
spec hash and the draft notice.
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from itertools import pairwise
from typing import Literal, Self, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from ampergate.drawing.model import Item, Line, Rect, Role, Text, TextContent
from ampergate.drawing.textwidth import box_width, text_width
from ampergate.i18n.errors import AgError, fail, msg
from ampergate.spec.model import Document, Engineer, Revision, Spec

REVISIONS_SHOWN = 4
PAD = 1.5  # text to cell edge
BOLD = 1.08  # bold text needs a little more room

DRAWING_FIELDS = ("drawing.scale", "drawing.sheet")
SPEC_FIELDS = (
    "project.name",
    *(f"document.{f}" for f in Document.model_fields if f not in ("designer", "revisions")),
    *(f"document.designer.{f}" for f in Engineer.model_fields),
)


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class SheetSize(_M):
    name: str
    width: float = Field(gt=0)
    height: float = Field(gt=0)


class TitleGrid(_M):
    """Title block sizes in mm; the last four are text heights."""

    width: float = Field(gt=0)
    columns: int = Field(gt=0)
    logo_w: float = Field(gt=0)
    band_h: float = Field(gt=0)
    cell_h: float = Field(gt=0)
    title_h: float = Field(gt=0)
    foot_h: float = Field(gt=0)
    rev_h: float = Field(gt=0)
    sheet_w: float = Field(gt=0)
    caption: float = Field(gt=0)
    text: float = Field(gt=0)
    project: float = Field(gt=0)
    title: float = Field(gt=0)


class TemplateField(_M):
    field: str
    required: bool = False
    source: str | None = None
    verified: bool = False
    note: str | None = None

    @model_validator(mode="after")
    def _check(self) -> Self:
        if self.field not in SPEC_FIELDS + DRAWING_FIELDS:
            raise fail("template_unknown_field", field=self.field)
        if self.required and (self.field in DRAWING_FIELDS or not self.source):
            raise fail("template_required_needs_source", field=self.field)
        return self


class Template(_M):
    name: str
    version: str
    status: Literal["generic", "draft", "verified"]
    company: str | None = None
    source: str
    sheets: list[SheetSize] = []
    title_block: TitleGrid
    fields: list[TemplateField]


class TemplateError(AgError):
    pass


@cache
def load_template(name: str) -> Template:
    path = files("ampergate.layout").joinpath("templates", f"{name}.yaml")
    if not path.is_file():
        raise TemplateError([msg("project.template", "template_unknown", name=name)])
    return Template.model_validate(cast(object, yaml.safe_load(path.read_text(encoding="utf-8"))))


def spec_value(spec: Spec, path: str) -> str | None:
    """The spec value of a title block field path, or None when empty."""
    if path == "project.name":
        return spec.project.name
    parts = path.split(".")[1:]
    node: object = spec.document
    for p in parts:
        node = getattr(node, p)
    return cast(str | None, node)


def missing_required(spec: Spec, tpl: Template) -> list[TemplateField]:
    return [f for f in tpl.fields if f.required and spec_value(spec, f.field) is None]


def fit_sheet(tpl: Template, width: float, height: float) -> tuple[float, float]:
    """Smallest template sheet (area, then name) that holds width x height; else the size itself."""
    fitting = [s for s in tpl.sheets if s.width >= width and s.height >= height]
    if not fitting:
        return width, height
    best = min(fitting, key=lambda s: (s.width * s.height, s.name))
    return best.width, best.height


def _cells(tpl: Template) -> list[TemplateField]:
    """Fields that get a cell of their own; project name, scale and sheet have fixed places."""
    return [f for f in tpl.fields if f.field not in ("project.name", *DRAWING_FIELDS)]


def _revisions(spec: Spec, show_all: bool) -> list[Revision]:
    """The revisions the block lists: the last REVISIONS_SHOWN, or all of them (cover)."""
    return spec.document.revisions if show_all else spec.document.revisions[-REVISIONS_SHOWN:]


def block_height(spec: Spec, tpl: Template, all_revisions: bool = False) -> float:
    g = tpl.title_block
    n = len(_revisions(spec, all_revisions))
    field_rows = -(-len(_cells(tpl)) // g.columns)
    return (n + 1 if n else 0) * g.rev_h + g.band_h + field_rows * g.cell_h + g.title_h + g.foot_h


def _width(content: TextContent, height: float) -> float:
    if content.key is not None:
        return box_width(content.key, height, **content.args)
    assert content.literal is not None
    return max(-(-round(text_width(content.literal, height) * 100, 6) // 1) / 100, 0.01)


def _fitted(content: TextContent, height: float, room: float, smallest: float) -> float:
    """`height`, lowered (not below `smallest`) so that the text fits `room` without squeezing."""
    need = _width(content, height) * BOLD
    return height if need <= room else max(smallest, int(height * room / need * 10) / 10)


def sheet_number_box(tpl: Template, content: TextContent, height: float) -> float:
    """Box width of the sheet number text in the title block (heading, inside its cell)."""
    return round(min(_width(content, height) * BOLD, tpl.title_block.sheet_w - 2 * PAD), 2)


def title_block(
    spec: Spec,
    tpl: Template,
    corner: tuple[float, float],
    drawing: dict[str, TextContent],
    spec_hash12: str,
    all_revisions: bool = False,
) -> list[Item]:
    """Title block items with its bottom-right corner at `corner`. `drawing` holds the
    layout-filled values: title, scale, sheet."""
    right, bottom = corner
    g = tpl.title_block
    x0 = right - g.width
    height = block_height(spec, tpl, all_revisions)
    items: list[Item] = [Rect(ref="sheet", role="frame", x=x0, y=bottom, w=g.width, h=height)]

    def text(role: Role, x: float, y: float, content: TextContent, room: float, h: float) -> None:
        w = min(_width(content, h) * (BOLD if role == "heading" else 1), room)
        items.append(Text(ref="sheet", role=role, x=x, y=y, height=h, box_w=round(w, 2), content=content))

    def rule(x1: float, y1: float, x2: float, y2: float) -> None:
        items.append(Line(ref="sheet", role="table", x1=x1, y1=y1, x2=x2, y2=y2))

    def cell(x: float, y: float, w: float, h: float, caption: str, value: TextContent, size: float) -> None:
        """A cell with its lower left corner at (x, y): small caption on top, value below."""
        role: Role = "heading" if size > g.text else "label"
        size = _fitted(value, size, w - 2 * PAD, g.text)
        room = h - g.caption - PAD
        text("note", x + PAD, y + h - g.caption - 0.8, TextContent(key=caption), w - 2 * PAD, g.caption)
        text(role, x + PAD, y + (room - size) / 2, value, w - 2 * PAD, size)

    y = bottom + height
    revisions = _revisions(spec, all_revisions)
    if revisions:
        xs = [x0, x0 + 12, x0 + 36, right - 40]
        widths = [b - a for a, b in pairwise([*xs, right])]
        y -= g.rev_h
        for x, w, key in zip(xs, widths, ("no", "date", "text", "by"), strict=True):
            text(
                "note", x + PAD, y + (g.rev_h - g.caption) / 2, TextContent(key=f"tb.rev.{key}"), w - 2 * PAD, g.caption
            )
        for r in reversed(revisions):
            rule(x0, y, right, y)
            y -= g.rev_h
            for x, w, value in zip(xs, widths, (r.rev, r.date, r.text, r.by), strict=True):
                if value is not None:
                    text("label", x + PAD, y + (g.rev_h - g.text) / 2, TextContent(literal=value), w - 2 * PAD, g.text)
        for x in xs[1:]:
            rule(x, y, x, bottom + height)
        items.append(Line(ref="sheet", role="frame", x1=x0, y1=y, x2=right, y2=y))

    y -= g.band_h
    text("note", x0 + PAD, y + g.band_h - g.caption - 0.8, TextContent(key="tb.logo"), g.logo_w - 2 * PAD, g.caption)
    rule(x0 + g.logo_w, y, x0 + g.logo_w, y + g.band_h)
    name = TextContent(literal=spec.project.name)
    cell(x0 + g.logo_w, y, g.width - g.logo_w, g.band_h, "tb.project.name", name, g.project)

    cells = _cells(tpl)
    w = g.width / g.columns
    for i, f in enumerate(cells):
        col = i % g.columns
        if col == 0:
            rule(x0, y, right, y)
            y -= g.cell_h
        else:
            rule(x0 + col * w, y, x0 + col * w, y + g.cell_h)
        raw = spec_value(spec, f.field)
        empty = TextContent(key="tb.missing") if f.required else TextContent(literal="-")
        cell(x0 + col * w, y, w, g.cell_h, f"tb.{f.field}", TextContent(literal=raw) if raw else empty, g.text)

    items.append(Line(ref="sheet", role="frame", x1=x0, y1=y, x2=right, y2=y))
    y -= g.title_h
    x_sheet, x_scale = right - g.sheet_w, right - 2 * g.sheet_w + 12
    cell(x0, y, x_scale - x0, g.title_h, "tb.drawing.title", drawing["title"], g.title)
    cell(x_scale, y, x_sheet - x_scale, g.title_h, "tb.drawing.scale", drawing["scale"], g.text)
    cell(x_sheet, y, g.sheet_w, g.title_h, "tb.drawing.sheet", drawing["sheet"], g.title)
    revision = spec.document.current_revision()
    if revision is not None:
        rev = TextContent(key="tb.rev", args={"no": revision})
        rw = _width(rev, g.caption)
        text("note", right - PAD - rw, y + g.title_h - g.caption - 0.8, rev, rw, g.caption)
    rule(x_scale, y, x_scale, y + g.title_h)
    rule(x_sheet, y, x_sheet, y + g.title_h)
    rule(x0, y, right, y)

    draft = TextContent(key="drawing.title.draft")
    text("label", x0 + PAD, bottom + (g.foot_h - g.text) / 2, draft, g.width / 2, g.text)
    digest = TextContent(key="drawing.title.hash", args={"hash": spec_hash12})
    dw = _width(digest, g.caption)
    text("note", right - PAD - dw, bottom + (g.foot_h - g.caption) / 2, digest, dw, g.caption)
    return items
