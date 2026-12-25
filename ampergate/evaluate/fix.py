# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Fix plan and fix loop (phase 6 step 04, D-060).

`fix_plan` lists, for each finding, the spec fields its rule reads (rules/fix-hints.yaml) as
`<id>.<field>` targets for `spec patch`; it never chooses a value. `fix_loop` applies a given
edit list, re-checks and reports which findings were resolved and which appeared.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc import calculate
from ampergate.rules.builtin import run_checks
from ampergate.rules.profile import REPO_RULES, SHIPPED
from ampergate.spec.edit import Edit, EditError, apply_edits, locate
from ampergate.spec.load import parse_spec

Kind = Literal[
    "circuit",
    "panel",
    "room",
    "electrode",
    "lightning",
    "document",
    "compensation",
    "site",
    "earthing",
    "project",
    "supply",
    "generator",
]
SECTIONS: tuple[Kind, ...] = ("document", "compensation", "site", "earthing", "project", "supply", "generator")


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Hint(_M):
    kind: Kind
    fields: list[str]
    note: str | None = None


class HintFile(_M):
    hints: dict[str, list[Hint]]


class Candidate(_M):
    target: str
    via_template: str | None = None
    note: str | None = None


class PlanItem(_M):
    rule_id: str
    element_id: str
    value: float | None
    limit: float | None
    unit: str | None
    candidates: list[Candidate]


class LoopResult(_M):
    before: list[str]
    after: list[str]
    resolved: list[str]
    introduced: list[str]


class ScriptedFix(_M):
    finding: str
    set: list[str]


class FixFile(_M):
    fixes: dict[str, ScriptedFix]


def load_fixes(path: Path) -> dict[str, ScriptedFix]:
    return FixFile.model_validate(yaml.safe_load(path.read_text(encoding="utf-8"))).fixes


def seeded_data(seed_path: Path, root: Path) -> Any:
    """The faulty spec of one seed, as parsed YAML."""
    from ampergate.evaluate.seeded import Seed, apply_patch

    seed = Seed.model_validate(yaml.safe_load(seed_path.read_text(encoding="utf-8")))
    data = yaml.safe_load((root / seed.base).read_text(encoding="utf-8"))
    for p in seed.patch:
        apply_patch(data, p)
    return data


def hints_path() -> Path:
    return next(p for p in (REPO_RULES / "fix-hints.yaml", SHIPPED / "fix-hints.yaml") if p.is_file())


def load_hints(path: Path | None = None) -> dict[str, list[Hint]]:
    raw = yaml.safe_load((path or hints_path()).read_text(encoding="utf-8"))
    return HintFile.model_validate(raw).hints


def element_kind(data: Any, element: str) -> tuple[Kind | None, str | None]:
    """(kind, template name when the element comes from a panel template)."""
    try:
        path = locate(data, element)
    except EditError as err:
        if err.msgs and err.msgs[0].key == "edit_from_template":
            args = err.msgs[0].args
            local = element.removeprefix(f"{args['entry']}-")
            kind: Kind = "circuit" if "-" in local else "panel"
            return kind, args["template"]
        return None, None
    head = path[0]
    kinds: dict[str, Kind] = {"rooms": "room", "earthing": "electrode", "lightning": "lightning"}
    if head == "panels":
        return ("circuit" if len(path) > 2 else "panel"), None
    if head in kinds:
        return kinds[str(head)], None
    return (head, None) if head in SECTIONS else (None, None)


def fix_plan(data: Any, hints: dict[str, list[Hint]] | None = None) -> list[PlanItem]:
    """One item per finding of the spec, in finding order."""
    table = load_hints() if hints is None else hints
    spec = parse_spec(data)
    items: list[PlanItem] = []
    for f in run_checks(spec, calculate(spec)).findings:
        kind, template = element_kind(data, f.element_id)
        candidates: list[Candidate] = []
        for hint in table.get(f.rule_id, []):
            if hint.kind in SECTIONS:
                owner, via = hint.kind, None
            elif hint.kind == kind:
                owner, via = f.element_id, template
            else:
                continue
            candidates += [Candidate(target=f"{owner}.{x}", via_template=via, note=hint.note) for x in hint.fields]
        items.append(
            PlanItem(
                rule_id=f.rule_id,
                element_id=f.element_id,
                value=f.value,
                limit=f.limit,
                unit=f.unit,
                candidates=candidates,
            )
        )
    return items


def _keys(data: Any) -> list[str]:
    spec = parse_spec(data)
    return sorted({f"{f.rule_id} {f.element_id}" for f in run_checks(spec, calculate(spec)).findings})


def fix_loop(data: Any, edits: list[Edit]) -> LoopResult:
    """Apply the edits to a copy, re-check, and report the finding delta."""
    before = _keys(data)
    patched, _ = apply_edits(copy.deepcopy(data), edits)
    after = _keys(patched)
    return LoopResult(
        before=before,
        after=after,
        resolved=[k for k in before if k not in after],
        introduced=[k for k in after if k not in before],
    )
