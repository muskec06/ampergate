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

from ampergate.data.model import BreakerTables, CableTables, DataPack, PackHeader

REPO_DATA = Path(__file__).resolve().parents[2] / "data"
SHIPPED = Path(__file__).resolve().parents[1] / "_packs"


class DataPackError(Exception):
    """A pack is missing or invalid; `lines` holds one message per problem."""

    def __init__(self, lines: list[str]) -> None:
        super().__init__("\n".join(lines))
        self.lines = lines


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
        raise DataPackError([f"{path}: {str(err).splitlines()[0]}"]) from None


def _errors(prefix: str, err: ValidationError) -> list[str]:
    return [
        f"{prefix}{'.'.join(str(p) for p in e['loc'])}: {e['msg'].removeprefix('Value error, ')}" for e in err.errors()
    ]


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
        if header.name != name:
            raise DataPackError([f"pack {name}: pack.yaml name '{header.name}' differs from the folder name"])
        return DataPack(
            header=header,
            installation_methods=cables.installation_methods if cables else {},
            cable_types=cables.cable_types if cables else {},
            breaker_series=breakers.breaker_series if breakers else {},
        )
    except ValidationError as err:
        raise DataPackError(_errors(f"pack {name}: ", err)) from None


def load_pack(name: str) -> DataPack:
    """Load a pack by name from the search path."""
    packs = list_packs()
    if name not in packs:
        raise DataPackError([f"pack {name}: not found (known: {', '.join(packs) or 'none'})"])
    return load_pack_dir(packs[name])
