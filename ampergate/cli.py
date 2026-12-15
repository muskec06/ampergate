# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Command line entry point."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ampergate import __version__
from ampergate.calc import calculate, to_json
from ampergate.drawing import describe as describe_drawing
from ampergate.drawing import read_agd
from ampergate.i18n import LANGUAGES, t
from ampergate.render import render_svg
from ampergate.report import findings_json, summary_text
from ampergate.rules import run_checks
from ampergate.spec import Spec, SpecError, load_spec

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


def _load(path: Path) -> Spec:
    """Load a spec or exit with code 2, printing one error per line."""
    try:
        return load_spec(path)
    except SpecError as err:
        for line in err.lines:
            typer.echo(line, err=True)
        raise typer.Exit(2) from None


@app.command()
def validate(spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")]) -> None:
    """Validate a spec file and print a one-line summary or the errors."""
    loaded = _load(spec)
    typer.echo(t("cli.validate.ok", loaded.project.language, panels=len(loaded.panels), circuits=len(loaded.circuits)))


@app.command()
def calc(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
) -> None:
    """Calculate loads, demand, currents and phase balance; write calc.json."""
    loaded = _load(spec)
    out.mkdir(parents=True, exist_ok=True)
    target = out / "calc.json"
    target.write_text(to_json(calculate(loaded)), encoding="utf-8")
    typer.echo(t("cli.wrote", loaded.project.language, path=target))


@app.command()
def check(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    lang: Annotated[str | None, typer.Option("--lang", help="en or tr (default: project.language).")] = None,
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
) -> None:
    """Run calculations and checks; write findings.json and summary.txt. Exit 0 ok, 1 errors, 2 could not run."""
    if lang is not None and lang not in LANGUAGES:
        typer.echo(f"--lang: use one of {', '.join(LANGUAGES)}", err=True)
        raise typer.Exit(2)
    loaded = _load(spec)
    language = lang or loaded.project.language
    calc_result = calculate(loaded)
    report = run_checks(loaded, calc_result)
    out.mkdir(parents=True, exist_ok=True)
    (out / "calc.json").write_text(to_json(calc_result), encoding="utf-8")
    (out / "findings.json").write_text(findings_json(report), encoding="utf-8")
    summary = summary_text(report, language)
    (out / "summary.txt").write_text(summary, encoding="utf-8")
    typer.echo(summary, nl=False)
    raise typer.Exit(report.exit_code())


@app.command()
def describe(
    drawing: Annotated[Path, typer.Argument(help="Drawing file (.agd.json).")],
    spec: Annotated[Path | None, typer.Option("--spec", help="Spec file; list drawing refs not found in it.")] = None,
) -> None:
    """Describe an AGD drawing in at most 40 lines."""
    try:
        loaded = read_agd(drawing)
    except (OSError, ValueError) as err:
        typer.echo(f"{drawing}: {str(err).splitlines()[0]}", err=True)
        raise typer.Exit(2) from None
    ids: set[str] | None = None
    if spec is not None:
        s = _load(spec)
        ids = {p.id for p in s.panels} | {c.id for c in s.circuits}
    typer.echo(describe_drawing(loaded, ids), nl=False)


@app.command()
def render(
    drawing: Annotated[Path, typer.Argument(help="Drawing file (.agd.json).")],
    fmt: Annotated[str, typer.Option("--format", help="Output format: svg.")] = "svg",
    lang: Annotated[str, typer.Option("--lang", help="en or tr.")] = "en",
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
) -> None:
    """Render an AGD drawing; writes <name>.<lang>.<format>."""
    if fmt != "svg":
        typer.echo("--format: use svg", err=True)
        raise typer.Exit(2)
    if lang not in LANGUAGES:
        typer.echo(f"--lang: use one of {', '.join(LANGUAGES)}", err=True)
        raise typer.Exit(2)
    try:
        loaded = read_agd(drawing)
    except (OSError, ValueError) as err:
        typer.echo(f"{drawing}: {str(err).splitlines()[0]}", err=True)
        raise typer.Exit(2) from None
    out.mkdir(parents=True, exist_ok=True)
    stem = drawing.name.removesuffix(".json").removesuffix(".agd")
    target = out / f"{stem}.{lang}.{fmt}"
    target.write_text(render_svg(loaded, lang), encoding="utf-8")
    typer.echo(t("cli.wrote", lang, path=target))
