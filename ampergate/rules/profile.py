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

from ampergate.i18n.errors import AgError, Msg, dotted, from_validation, msg
from ampergate.rules.model import Profile, ProfileHeader, Rule, RuleFile
from ampergate.spec.model import DemandMethod, Limit, LimitOrigin, Limits, ReactiveLimit, RuleRef, Spec, VdLimit

REPO_RULES = Path(__file__).resolve().parents[2] / "rules"
SHIPPED = Path(__file__).resolve().parents[1] / "_rules"


class ProfileError(AgError):
    """A profile is missing or invalid; `lines` holds one message per problem."""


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
        raise ProfileError([msg(str(path), "file_error", detail=str(err).splitlines()[0])]) from None


def _errors(prefix: str, err: ValidationError) -> list[Msg]:
    return from_validation(err, dotted(prefix))


def load_profile_dir(folder: Path) -> Profile:
    """Load one profile folder; rule ids and limit keys must be unique."""
    name = folder.name
    try:
        header = ProfileHeader.model_validate(_read(folder / "profile.yaml"))
    except ValidationError as err:
        raise ProfileError(_errors(f"profile {name}: profile.yaml: ", err)) from None
    if header.name != name:
        raise ProfileError([msg(f"profile {name}", "name_mismatch", file="profile.yaml", name=header.name)])
    rules: list[Rule] = []
    methods: list[DemandMethod] = []
    errors: list[Msg] = []
    for file in header.rule_files:
        try:
            content = RuleFile.model_validate(_read(folder / file))
            rules += content.rules
            methods += content.demand_methods
        except ValidationError as err:
            errors += _errors(f"profile {name}: {file}: ", err)
    ids: set[str] = set()
    keys: set[str] = set()
    for r in rules:
        if r.id in ids:
            errors.append(msg(f"profile {name}", "profile_duplicate_id", id=r.id))
        if r.key in keys:
            errors.append(msg(f"profile {name}", "profile_duplicate_key", id=r.id, key=r.key))
        ids.add(r.id)
        keys.add(r.key)
    names: set[str] = set()
    for m in methods:
        if m.id in ids:
            errors.append(msg(f"profile {name}", "profile_duplicate_id", id=m.id))
        if m.method in names:
            errors.append(msg(f"profile {name}", "profile_duplicate_method", id=m.id, method=m.method))
        ids.add(m.id)
        names.add(m.method)
    if errors:
        raise ProfileError(errors)
    return Profile(header=header, rules=rules, demand_methods=methods)


def load_profile(name: str) -> Profile:
    """Load a profile by name from the search path."""
    profiles = list_profiles()
    if name not in profiles:
        raise ProfileError([msg(f"profile {name}", "not_found", known=", ".join(profiles) or "-")])
    return load_profile_dir(profiles[name])


def apply_profile(spec: Spec, profile: Profile) -> Spec:
    """The spec with the profile's limits merged in (spec limits win) and the profile's data pack
    used when the spec names none."""
    own = spec.limits
    origins: dict[str, LimitOrigin] = {}
    imbalance = own.phase_imbalance_pct
    earth = own.earth_resistance_ohm
    spare = own.panel_spare_pct
    ratio = own.selectivity_ratio
    loading = own.transformer_loading_pct
    coordination = own.cable_breaker_coordination
    min_cs = dict(own.min_cross_section_mm2)
    vd = dict(own.voltage_drop_pct)
    reactive = list(own.reactive_ratio_pct)
    for key in (
        *(["phase_imbalance_pct"] if imbalance else []),
        *(["earth_resistance_ohm"] if earth else []),
        *(["panel_spare_pct"] if spare else []),
        *(["selectivity_ratio"] if ratio else []),
        *(["transformer_loading_pct"] if loading else []),
        *(["cable_breaker_coordination"] if coordination else []),
        *(f"min_cross_section_mm2.{k}" for k in min_cs),
        *(f"voltage_drop_pct.{k}" for k in vd),
        *(f"reactive_ratio_pct.{r.min_va:g}" for r in reactive),
    ):
        origins[key] = "spec"
    spec_reactive = bool(reactive)
    for r in profile.rules:
        if r.key in origins or (spec_reactive and r.check == "reactive_ratio_pct"):
            continue
        origins[r.key] = "profile"
        if r.check == "phase_imbalance_pct" and r.value is not None:
            imbalance = Limit(value=r.value, source=r.source, verified=r.verified)
        elif r.check == "earth_resistance_ohm" and r.value is not None:
            earth = Limit(value=r.value, source=r.source, verified=r.verified)
        elif r.check == "panel_spare_pct" and r.value is not None:
            spare = Limit(value=r.value, source=r.source, verified=r.verified)
        elif r.check == "transformer_loading_pct" and r.value is not None:
            loading = Limit(value=r.value, source=r.source, verified=r.verified)
        elif r.check == "selectivity_ratio" and r.value is not None:
            ratio = Limit(value=r.value, source=r.source, verified=r.verified)
        elif r.check == "cable_breaker_coordination":
            coordination = RuleRef(source=r.source, verified=r.verified)
        elif r.check == "min_cross_section_mm2" and r.value is not None and r.applies_to not in (None, "final"):
            min_cs[r.applies_to] = Limit(value=r.value, source=r.source, verified=r.verified)
        elif r.check == "voltage_drop_pct" and r.value is not None and r.applies_to and r.scope:
            vd[r.applies_to] = VdLimit(value=r.value, source=r.source, verified=r.verified, scope=r.scope)
        elif r.check == "reactive_ratio_pct" and r.value is not None and r.min_va is not None:
            reactive.append(ReactiveLimit(value=r.value, source=r.source, verified=r.verified, min_va=r.min_va))
    limits = Limits(
        phase_imbalance_pct=imbalance,
        cable_breaker_coordination=coordination,
        min_cross_section_mm2=dict(sorted(min_cs.items())),
        voltage_drop_pct=dict(sorted(vd.items())),
        reactive_ratio_pct=sorted(reactive, key=lambda r: r.min_va),
        earth_resistance_ohm=earth,
        panel_spare_pct=spare,
        selectivity_ratio=ratio,
        transformer_loading_pct=loading,
    )
    project = spec.project
    if project.data_pack is None and profile.header.data_pack is not None:
        project = project.model_copy(update={"data_pack": profile.header.data_pack})
    return spec.model_copy(
        update={
            "limits": limits,
            "limit_origins": dict(sorted(origins.items())),
            "project": project,
            "demand_methods": {m.method: m for m in sorted(profile.demand_methods, key=lambda m: m.method)},
        }
    )
