# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Command line entry point."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ampergate import __version__

app = typer.Typer(add_completion=False, no_args_is_help=True, help="Electrical documents from a text spec.")


def _version(value: bool) -> None:
    if value:
        typer.echo(f"ampergate {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool, typer.Option("--version", callback=_version, is_eager=True, help="Print the version and exit.")
    ] = False,
) -> None:
    """Electrical documents from a text spec."""


@app.command()
def validate(spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")]) -> None:
    """Validate a spec file (not implemented yet)."""
    typer.echo(f"validate: not implemented yet ({spec})")
