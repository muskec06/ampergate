# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Renderer style as data: role -> stroke, text font. AGD itself holds no styling."""

from __future__ import annotations

from functools import cache
from importlib.resources import files
from typing import Annotated, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field

from ampergate.drawing.model import Role


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RoleStyle(_M):
    stroke: Annotated[str, Field(pattern=r"^#[0-9a-f]{6}$")]
    width: Annotated[float, Field(gt=0)]
    dash: list[Annotated[float, Field(gt=0)]] = []
    fill: Annotated[str, Field(pattern=r"^#[0-9a-f]{6}$")] | None = None
    """Fill of closed shapes; a filled role is drawn without its outline."""
    text: Annotated[str, Field(pattern=r"^#[0-9a-f]{6}$")] | None = None
    """Text colour; the default is `text.fill`."""
    bold: bool = False


class TextStyle(_M):
    font_family: str
    fill: Annotated[str, Field(pattern=r"^#[0-9a-f]{6}$")]
    baseline: Annotated[float, Field(ge=0, lt=1)]
    cell_padding: Annotated[float, Field(ge=0)]
    table_header_fill: Annotated[str, Field(pattern=r"^#[0-9a-f]{6}$")]
    table_strong_fill: Annotated[str, Field(pattern=r"^#[0-9a-f]{6}$")]


class DxfLayer(_M):
    name: Annotated[str, Field(pattern=r"^[A-Z0-9_-]+$")]
    color: Annotated[int, Field(ge=1, le=255)]
    lineweight: Annotated[int, Field(ge=0, le=211)]
    dashed: bool = False


class DxfStyle(_M):
    text_font: str
    bold_font: str
    layers: dict[Role, DxfLayer]


class Style(_M):
    background: Annotated[str, Field(pattern=r"^#[0-9a-f]{6}$")]
    text: TextStyle
    roles: dict[Role, RoleStyle]
    dxf: DxfStyle


@cache
def default_style() -> Style:
    text = files("ampergate.render").joinpath("style.yaml").read_text(encoding="utf-8")
    return Style.model_validate(cast(object, yaml.safe_load(text)))
