# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Find and load rule profiles; merge a profile's limits with the spec's own limits.

Search path, first match wins: directories in AMPERGATE_RULES_PATH (os.pathsep separated),
profiles shipped in the wheel (ampergate/_rules), then the repository's rules/ folder.
Precedence: a limit in the spec `limits` section replaces the profile's limit with the same key
(check, plus element kind for per-kind checks); `Spec.limit_origins` records where each came from.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import cast

import yaml
from pydantic import ValidationError

from ampergate.rules.model import Profile, ProfileHeader, Rule, RuleFile
from ampergate.spec.model import Limit, LimitOrigin, Limits, RuleRef, Spec, VdLimit

REPO_RULES = Path(__file__).resolve().parents[2] / "rules"
SHIPPED = Path(__file__).resolve().parents[1] / "_rules"


class ProfileError(Exception):
    """A profile is missing or invalid; `lines` holds one message per problem."""

    def __init__(self, lines: list[str]) -> None:
        super().__init__("\n".join(lines))
        self.lines = lines


def search_path() -> list[Path]:
    env = os.environ.get("AMPERGATE_RULES_PATH", "")
    return [*(Path(p) for p in env.split(os.pathsep) if p), SHIPPED, REPO_RULES]


def list_profiles() -> dict[str, Path]:
    """Profile name -> folder, in search-path order (first wins)."""
    found: dict[str, Path] = {}
    for base in search_path():
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir()):
            if (d / "profile.yaml").is_file() and d.name not in found:
                found[d.name] = d
    return found


def _read(path: Path) -> object:
    try:
        return cast(object, yaml.safe_load(path.read_text(encoding="utf-8")))
    except (OSError, yaml.YAMLError) as err:
        raise ProfileError([f"{path}: {str(err).splitlines()[0]}"]) from None


def _errors(prefix: str, err: ValidationError) -> list[str]:
    return [
        f"{prefix}{'.'.join(str(p) for p in e['loc'])}: {e['msg'].removeprefix('Value error, ')}" for e in err.errors()
    ]


def load_profile_dir(folder: Path) -> Profile:
    """Load one profile folder; rule ids and limit keys must be unique."""
    name = folder.name
    try:
        header = ProfileHeader.model_validate(_read(folder / "profile.yaml"))
    except ValidationError as err:
        raise ProfileError(_errors(f"profile {name}: profile.yaml: ", err)) from None
    if header.name != name:
        raise ProfileError([f"profile {name}: profile.yaml name '{header.name}' differs from the folder name"])
    rules: list[Rule] = []
    errors: list[str] = []
    for file in header.rule_files:
        try:
            rules += RuleFile.model_validate(_read(folder / file)).rules
        except ValidationError as err:
            errors += _errors(f"profile {name}: {file}: ", err)
    ids: set[str] = set()
    keys: set[str] = set()
    for r in rules:
        if r.id in ids:
            errors.append(f"profile {name}: rule id {r.id} is used twice")
        if r.key in keys:
            errors.append(f"profile {name}: rule {r.id}: a second rule sets {r.key}")
        ids.add(r.id)
        keys.add(r.key)
    if errors:
        raise ProfileError(errors)
    return Profile(header=header, rules=rules)


def load_profile(name: str) -> Profile:
    """Load a profile by name from the search path."""
    profiles = list_profiles()
    if name not in profiles:
        raise ProfileError([f"profile {name}: not found (known: {', '.join(profiles) or 'none'})"])
    return load_profile_dir(profiles[name])


def apply_profile(spec: Spec, profile: Profile) -> Spec:
    """The spec with the profile's limits merged in (spec limits win) and the profile's data pack
    used when the spec names none."""
    own = spec.limits
    origins: dict[str, LimitOrigin] = {}
    imbalance = own.phase_imbalance_pct
    coordination = own.cable_breaker_coordination
    min_cs = dict(own.min_cross_section_mm2)
    vd = dict(own.voltage_drop_pct)
    for key in (
        *(["phase_imbalance_pct"] if imbalance else []),
        *(["cable_breaker_coordination"] if coordination else []),
        *(f"min_cross_section_mm2.{k}" for k in min_cs),
        *(f"voltage_drop_pct.{k}" for k in vd),
    ):
        origins[key] = "spec"
    for r in profile.rules:
        if r.key in origins:
            continue
        origins[r.key] = "profile"
        if r.check == "phase_imbalance_pct" and r.value is not None:
            imbalance = Limit(value=r.value, source=r.source, verified=r.verified)
        elif r.check == "cable_breaker_coordination":
            coordination = RuleRef(source=r.source, verified=r.verified)
        elif r.check == "min_cross_section_mm2" and r.value is not None and r.applies_to not in (None, "final"):
            min_cs[r.applies_to] = Limit(value=r.value, source=r.source, verified=r.verified)
        elif r.check == "voltage_drop_pct" and r.value is not None and r.applies_to and r.scope:
            vd[r.applies_to] = VdLimit(value=r.value, source=r.source, verified=r.verified, scope=r.scope)
    limits = Limits(
        phase_imbalance_pct=imbalance,
        cable_breaker_coordination=coordination,
        min_cross_section_mm2=dict(sorted(min_cs.items())),
        voltage_drop_pct=dict(sorted(vd.items())),
    )
    project = spec.project
    if project.data_pack is None and profile.header.data_pack is not None:
        project = project.model_copy(update={"data_pack": profile.header.data_pack})
    return spec.model_copy(
        update={"limits": limits, "limit_origins": dict(sorted(origins.items())), "project": project}
    )
