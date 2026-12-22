# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Translatable error messages.

An error is a list of `Msg`: a location (spec path or file, never translated), an i18n key
under `err.` and its arguments. `AgError.lines` renders English (logs, tests); `render(lang)`
renders any language. Validator errors raised with `fail(code, **args)` carry their code
through pydantic (`PydanticCustomError`); pydantic's own error types map to `err.<type>`,
and a type without a key falls back to pydantic's English text.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import LiteralString, cast

from pydantic import ValidationError
from pydantic_core import PydanticCustomError

from ampergate.i18n import strings, t


@dataclass(frozen=True)
class Msg:
    where: str
    key: str
    args: dict[str, str] = field(default_factory=dict[str, str])
    fallback: str | None = None

    def render(self, lang: str = "en") -> str:
        if self.fallback is not None and f"err.{self.key}" not in strings(lang):
            text = self.fallback
        else:
            text = t(f"err.{self.key}", lang, **self.args)
        return f"{self.where}: {text}" if self.where else text

    def under(self, prefix: str) -> Msg:
        """The same message with `prefix` in front of its location."""
        return Msg(f"{prefix}: {self.where}" if self.where else prefix, self.key, self.args, self.fallback)


def msg(where: str, code: str, /, **args: object) -> Msg:
    return Msg(where, code, {k: str(v) for k, v in args.items()})


class AgError(Exception):
    """Validation failed; one `Msg` per problem."""

    def __init__(self, msgs: list[Msg]) -> None:
        self.msgs = msgs
        super().__init__("\n".join(self.lines))

    @property
    def lines(self) -> list[str]:
        return self.render("en")

    def render(self, lang: str) -> list[str]:
        return [m.render(lang) for m in self.msgs]


def fail(code: str, **args: object) -> PydanticCustomError:
    """An error for a pydantic validator: `raise fail("spec_power_both")`; text from `err.<code>`."""
    params = {k: str(v) for k, v in args.items()}
    return PydanticCustomError(cast(LiteralString, code), cast(LiteralString, t(f"err.{code}", "en", **params)), params)


def from_validation(err: ValidationError, where: Callable[[tuple[int | str, ...]], str]) -> list[Msg]:
    """One Msg per pydantic error; `where` renders the error location."""
    out: list[Msg] = []
    for e in err.errors():
        loc = tuple(p for p in e["loc"] if not (isinstance(p, str) and ("[" in p or p.startswith("function-"))))
        ctx = {k: str(v) for k, v in (e.get("ctx") or {}).items()}
        if e["type"] == "literal_error" and "expected" in ctx:
            ctx["expected"] = ctx["expected"].replace(" or ", ", ")  # pydantic joins the last option with "or"
        out.append(Msg(where(loc), e["type"], ctx, e["msg"].removeprefix("Value error, ")))
    return out


def dotted(prefix: str) -> Callable[[tuple[int | str, ...]], str]:
    """Location renderer `prefix` + dotted path (data packs, profiles)."""
    return lambda loc: f"{prefix}{'.'.join(str(p) for p in loc)}"
