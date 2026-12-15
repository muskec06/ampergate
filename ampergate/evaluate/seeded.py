# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Seeded-fault evaluation.

A seed file (eval/seeded/*.yaml) names a base spec, patches that inject one fault, the result
that fault must cause and the other new results it is known to cause (`also`):

    base: examples/apartment-block.yaml
    fault: one sentence
    patch:
      - {op: set, path: panels/common/circuits/pump/breaker, value: {series: mcb-demo-c, rated_a: 6}}
    expect: {rule: AG-SEL-001, element: common-pump}
    also: []

Paths are '/'-separated; inside a list a segment selects the item with that `id`. Ops: set,
remove, append. Results compared with the unpatched base spec: findings as `rule element`,
voltage drops not calculated as `not-calculated element`, a spec error as `spec-error <text>`.
A seed is detected when its expected result is new; other new results not listed in `also`
count as false positives. eval/seeded/baseline.yaml lists the base spec's own results.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc import calculate
from ampergate.rules.builtin import run_checks
from ampergate.spec import SpecError, parse_spec


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Patch(_M):
    op: Literal["set", "remove", "append"]
    path: str
    value: Any = None


class Expect(_M):
    rule: str | None = None
    element: str | None = None
    not_calculated: str | None = None
    spec_error: str | None = None

    def result(self) -> str:
        if self.rule is not None and self.element is not None:
            return f"{self.rule} {self.element}"
        if self.not_calculated is not None:
            return f"not-calculated {self.not_calculated}"
        if self.spec_error is not None:
            return f"spec-error {self.spec_error}"
        raise ValueError("expect: give rule and element, not_calculated or spec_error")


class Seed(_M):
    base: str
    fault: str
    patch: list[Patch]
    expect: Expect
    also: list[str] = []


class Baseline(_M):
    base: str
    results: list[str]


class SeedResult(_M):
    name: str
    fault: str
    expected: str
    detected: bool
    false_positives: list[str]
    new_results: list[str]


def _child(node: Any, seg: str) -> Any:
    if isinstance(node, list):
        for item in cast(list[Any], node):
            if isinstance(item, dict):
                entry = cast(dict[str, Any], item)
                if entry.get("id") == seg:
                    return entry
        raise KeyError(seg)
    return cast(dict[str, Any], node)[seg]


def apply_patch(data: Any, patch: Patch) -> None:
    """Apply one patch in place; raises KeyError for a path that does not exist."""
    *parents, last = patch.path.split("/")
    node = data
    for seg in parents:
        node = _child(node, seg)
    if patch.op == "append":
        cast(list[Any], _child(node, last)).append(copy.deepcopy(patch.value))
    elif isinstance(node, list):
        items = cast(list[Any], node)
        index = items.index(_child(items, last))
        if patch.op == "remove":
            del items[index]
        else:
            items[index] = copy.deepcopy(patch.value)
    elif patch.op == "remove":
        del cast(dict[str, Any], node)[last]
    else:
        cast(dict[str, Any], node)[last] = copy.deepcopy(patch.value)


def results(data: Any) -> list[str]:
    """Sorted results of one spec (data as parsed YAML)."""
    try:
        spec = parse_spec(data)
    except SpecError as err:
        return sorted(f"spec-error {line}" for line in err.lines)
    report = run_checks(spec, calculate(spec))
    out = {f"{f.rule_id} {f.element_id}" for f in report.findings}
    out |= {f"not-calculated {e}" for e in report.not_calculated}
    return sorted(out)


def _yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _matches(result: str, expected: str) -> bool:
    if expected.startswith("spec-error "):
        return result.startswith("spec-error ") and expected.removeprefix("spec-error ") in result
    return result == expected


def evaluate_seed(path: Path, root: Path) -> SeedResult:
    seed = Seed.model_validate(_yaml(path))
    base = _yaml(root / seed.base)
    before = set(results(base))
    data = copy.deepcopy(base)
    for p in seed.patch:
        apply_patch(data, p)
    new = [r for r in results(data) if r not in before]
    expected = seed.expect.result()
    detected = any(_matches(r, expected) for r in new)
    known = [expected, *seed.also]
    false_pos = [r for r in new if not any(_matches(r, k) for k in known)]
    return SeedResult(
        name=path.stem,
        fault=seed.fault,
        expected=expected,
        detected=detected,
        false_positives=false_pos,
        new_results=new,
    )


def evaluate_all(folder: Path, root: Path) -> tuple[list[str], list[str], list[SeedResult]]:
    """(baseline as listed, baseline as found, one result per seed file sorted by name)."""
    baseline = Baseline.model_validate(_yaml(folder / "baseline.yaml"))
    found = results(_yaml(root / baseline.base))
    seeds = [evaluate_seed(p, root) for p in sorted(folder.glob("*.yaml")) if p.name != "baseline.yaml"]
    return sorted(baseline.results), found, seeds


def report_md(date: str, listed: list[str], found: list[str], seeds: list[SeedResult]) -> str:
    """Markdown report: per-seed table, then detected / missed / false positives per rule."""
    lines = [f"# Seeded-fault evaluation — {date}", ""]
    lines.append(f"Base spec results: {len(found)} (baseline lists {len(listed)}; equal: {listed == found})")
    lines += ["", "| Seed | Expected | Detected | False positives | Fault |", "| --- | --- | --- | --- | --- |"]
    for s in seeds:
        fp = ", ".join(s.false_positives) or "none"
        lines.append(f"| {s.name} | {s.expected} | {'yes' if s.detected else 'NO'} | {fp} | {s.fault} |")
    per: dict[str, list[int]] = {}
    for s in seeds:
        rule = s.expected.split(" ")[0]
        row = per.setdefault(rule, [0, 0, 0])
        row[0 if s.detected else 1] += 1
        row[2] += len(s.false_positives)
    lines += ["", "| Rule / result kind | Detected | Missed | False positives |", "| --- | --- | --- | --- |"]
    lines += [f"| {r} | {d} | {m} | {f} |" for r, (d, m, f) in sorted(per.items())]
    total = len(seeds)
    hit = sum(s.detected for s in seeds)
    lines += ["", f"Detected {hit} of {total}; false positives {sum(len(s.false_positives) for s in seeds)}."]
    return "\n".join(lines) + "\n"
