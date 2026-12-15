# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from typer.testing import CliRunner

from ampergate import __version__
from ampergate.cli import app

runner = CliRunner()


def test_help() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "validate" in result.output


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_validate_stub() -> None:
    result = runner.invoke(app, ["validate", "x.yaml"])
    assert result.exit_code == 0
    assert "not implemented" in result.output
