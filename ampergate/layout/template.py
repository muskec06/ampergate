# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Drawing templates (layout/templates/<name>.yaml): sheet sizes, title block grid and the title
block fields a distribution company or regulation asks for, each with its source.

A field path is `project.name`, `document.<field>`, `document.designer.<field>` (spec data) or
`drawing.scale`, `drawing.sheet` (filled by layout); the first row is always the drawing title. Labels are i18n keys
`tb.<path>`. A required spec field that is empty gives finding AG-TPL-001.
"""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from typing import Literal, Self, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from ampergate.drawing.model import Item, Line, Rect, Text, TextContent
from ampergate.drawing.textwidth import box_width, text_width
from ampergate.i18n.errors import AgError, fail, msg
from ampergate.spec.model import Document, Engineer, Spec

DRAWING_FIELDS = ("drawing.scale", "drawing.sheet")
SPEC_FIELDS = (
    "project.name",
    *(f"document.{f}" for f in Document.model_fields if f != "designer"),
    *(f"document.designer.{f}" for f in Engineer.model_fields),
)


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class SheetSize(_M):
    name: str
    width: float = Field(gt=0)
    height: float = Field(gt=0)


class TitleGrid(_M):
    width: float = Field(gt=0)
    label_w: float = Field(gt=0)
    row: float = Field(gt=0)
    text_height: float = Field(gt=0)
    title_text_height: float = Field(gt=0)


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


def block_height(tpl: Template) -> float:
    return (len(tpl.fields) + 3) * tpl.title_block.row


def _width(content: TextContent, height: float) -> float:
    if content.key is not None:
        return box_width(content.key, height, **content.args)
    assert content.literal is not None
    return max(-(-round(text_width(content.literal, height) * 100, 6) // 1) / 100, 0.01)


def title_block(
    spec: Spec, tpl: Template, corner: tuple[float, float], drawing: dict[str, TextContent], spec_hash12: str
) -> list[Item]:
    """Title block items with its bottom-right corner at `corner`. `drawing` holds the
    layout-filled values: title, scale, sheet."""
    right, bottom = corner
    g = tpl.title_block
    x0 = right - g.width
    height = block_height(tpl)
    items: list[Item] = [Rect(ref="sheet", role="frame", x=x0, y=bottom, w=g.width, h=height)]

    def text(x: float, y: float, content: TextContent, cell_w: float, h: float) -> None:
        w = min(_width(content, h), cell_w - 2)
        items.append(Text(ref="sheet", role="label", x=x + 1, y=y, height=h, box_w=round(w, 2), content=content))

    rows: list[tuple[TextContent | None, TextContent, float]] = []
    rows.append((None, drawing["title"], g.title_text_height))
    for f in tpl.fields:
        if f.field in DRAWING_FIELDS:
            value = drawing[f.field.split(".")[1]]
        else:
            raw = spec_value(spec, f.field)
            value = TextContent(literal=raw) if raw is not None else TextContent(key="tb.missing")
        rows.append((TextContent(key=f"tb.{f.field}"), value, g.text_height))
    rows.append((None, TextContent(key="drawing.title.hash", args={"hash": spec_hash12}), g.text_height))
    rows.append((None, TextContent(key="drawing.title.draft"), g.text_height))
    n_fields = len(tpl.fields)
    items.append(
        Line(
            ref="sheet",
            role="frame",
            x1=x0 + g.label_w,
            y1=bottom + 2 * g.row,
            x2=x0 + g.label_w,
            y2=bottom + (2 + n_fields) * g.row,
        )
    )
    for i, (label, value, h) in enumerate(rows):
        y = bottom + height - (i + 1) * g.row
        baseline = y + (g.row - h) / 2
        if i > 0:
            items.append(Rect(ref="sheet", role="frame", x=x0, y=y, w=g.width, h=g.row))
        if label is None:
            text(x0, baseline, value, g.width, h)
        else:
            text(x0, baseline, label, g.label_w, h)
            text(x0 + g.label_w, baseline, value, g.width - g.label_w, h)
    return items
