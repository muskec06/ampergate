# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Find and load data packs.

Search path, first match wins: directories in AMPERGATE_DATA_PATH (os.pathsep separated),
packs shipped in the wheel (ampergate/_packs), then the repository's data/ folder.
A pack is a folder with pack.yaml (header) and optional cables.yaml, breakers.yaml.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import cast

import yaml
from pydantic import ValidationError

from ampergate.data.model import (
    BreakerTables,
    BusbarTables,
    CableTables,
    CapacitorTables,
    DataPack,
    DeviceTables,
    EnclosureTables,
    GeneratorTables,
    LuminaireTables,
    ModuleTables,
    PackHeader,
    PlumbingTables,
)
from ampergate.i18n.errors import AgError, Msg, dotted, from_validation, msg

REPO_DATA = Path(__file__).resolve().parents[2] / "data"
SHIPPED = Path(__file__).resolve().parents[1] / "_packs"


class DataPackError(AgError):
    """A pack is missing or invalid; `lines` holds one message per problem."""


def search_path() -> list[Path]:
    env = os.environ.get("AMPERGATE_DATA_PATH", "")
    paths = [Path(p) for p in env.split(os.pathsep) if p]
    return [*paths, SHIPPED, REPO_DATA]


def list_packs() -> dict[str, Path]:
    """Pack name -> folder, in search-path order (first wins)."""
    found: dict[str, Path] = {}
    for base in search_path():
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir()):
            if (d / "pack.yaml").is_file() and d.name not in found:
                found[d.name] = d
    return found


def _read(path: Path) -> object:
    try:
        return cast(object, yaml.safe_load(path.read_text(encoding="utf-8")))
    except (OSError, yaml.YAMLError) as err:
        raise DataPackError([msg(str(path), "file_error", detail=str(err).splitlines()[0])]) from None


def _errors(prefix: str, err: ValidationError) -> list[Msg]:
    return from_validation(err, dotted(prefix))


def load_pack_dir(folder: Path) -> DataPack:
    """Load one pack folder; a pack without source or license does not load."""
    name = folder.name
    try:
        header = PackHeader.model_validate(_read(folder / "pack.yaml"))
        cables = (
            CableTables.model_validate(_read(folder / "cables.yaml")) if (folder / "cables.yaml").is_file() else None
        )
        breakers = (
            BreakerTables.model_validate(_read(folder / "breakers.yaml"))
            if (folder / "breakers.yaml").is_file()
            else None
        )
        capacitors = (
            CapacitorTables.model_validate(_read(folder / "capacitors.yaml"))
            if (folder / "capacitors.yaml").is_file()
            else None
        )
        luminaires = (
            LuminaireTables.model_validate(_read(folder / "luminaires.yaml"))
            if (folder / "luminaires.yaml").is_file()
            else None
        )
        modules = (
            ModuleTables.model_validate(_read(folder / "modules.yaml")).device_modules
            if (folder / "modules.yaml").is_file()
            else None
        )
        enclosures = (
            EnclosureTables.model_validate(_read(folder / "enclosures.yaml")).enclosures
            if (folder / "enclosures.yaml").is_file()
            else {}
        )
        devices = (
            DeviceTables.model_validate(_read(folder / "devices.yaml")).devices
            if (folder / "devices.yaml").is_file()
            else {}
        )
        busbars = (
            BusbarTables.model_validate(_read(folder / "busbars.yaml")).busbars
            if (folder / "busbars.yaml").is_file()
            else {}
        )
        generators = (
            GeneratorTables.model_validate(_read(folder / "generators.yaml")).generator_sets
            if (folder / "generators.yaml").is_file()
            else {}
        )
        plumbing = (
            PlumbingTables.model_validate(_read(folder / "plumbing.yaml"))
            if (folder / "plumbing.yaml").is_file()
            else None
        )
        if header.name != name:
            raise DataPackError([msg(f"pack {name}", "name_mismatch", file="pack.yaml", name=header.name)])
        return DataPack(
            header=header,
            installation_methods=cables.installation_methods if cables else {},
            cable_types=cables.cable_types if cables else {},
            breaker_series=breakers.breaker_series if breakers else {},
            capacitor_series=capacitors.capacitor_series if capacitors else {},
            luminaire_types=luminaires.luminaire_types if luminaires else {},
            device_modules=modules,
            enclosures=enclosures,
            devices=devices,
            busbars=busbars,
            generator_sets=generators,
            plumbing=plumbing,
        )
    except ValidationError as err:
        raise DataPackError(_errors(f"pack {name}: ", err)) from None


def load_pack(name: str) -> DataPack:
    """Load a pack by name from the search path."""
    packs = list_packs()
    if name not in packs:
        raise DataPackError([msg(f"pack {name}", "not_found", known=", ".join(packs) or "-")])
    return load_pack_dir(packs[name])
