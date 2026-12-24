# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""NL-to-spec support: schema command and the reference specs of eval/nl."""

from __future__ import annotations

import importlib.util
import json
from collections.abc import Callable
from pathlib import Path
from typing import cast

from typer.testing import CliRunner

from ampergate.cli import app

ROOT = Path(__file__).parent.parent
_SPEC = importlib.util.spec_from_file_location("eval_nl", ROOT / "scripts" / "eval_nl.py")
assert _SPEC is not None and _SPEC.loader is not None
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
check = cast(Callable[[Path], list[tuple[str, bool, str]]], _MOD.check)


def test_schema_command() -> None:
    res = CliRunner().invoke(app, ["spec", "schema"])
    assert res.exit_code == 0
    schema = json.loads(res.output)
    assert {"project", "supply", "panels", "rooms", "lightning"} <= set(schema["properties"])


def test_reference_specs_pass() -> None:
    results = check(ROOT / "eval" / "nl" / "ref")
    assert [r[0] for r in results] == ["shop", "duplex", "office"]
    assert all(ok for _, ok, _ in results), results


def test_wrong_counts_fail(tmp_path: Path) -> None:
    (tmp_path / "shop.yaml").write_text((ROOT / "eval" / "nl" / "ref" / "duplex.yaml").read_text(encoding="utf-8"))
    results = {cid: ok for cid, ok, _ in check(tmp_path)}
    assert results == {"shop": False, "duplex": False, "office": False}
