# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check specs produced from eval/nl/cases.yaml: each validates and has the expected counts.

Usage: uv run python scripts/eval_nl.py [folder]   (default eval/nl/ref)
Prints one line per case and a total; exit 1 when a case fails.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, cast

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ampergate.spec import SpecError, load_spec  # noqa: E402


def check(folder: Path) -> list[tuple[str, bool, str]]:
    data = cast(dict[str, Any], yaml.safe_load((ROOT / "eval" / "nl" / "cases.yaml").read_text(encoding="utf-8")))
    out: list[tuple[str, bool, str]] = []
    for case in cast(list[dict[str, Any]], data["cases"]):
        cid = str(case["id"])
        path = folder / f"{cid}.yaml"
        if not path.is_file():
            out.append((cid, False, "missing"))
            continue
        try:
            spec = load_spec(path)
        except SpecError as err:
            out.append((cid, False, "; ".join(err.lines)))
            continue
        got = {
            "panels": len(spec.panels),
            "circuits": len(spec.circuits),
            "rooms": len(spec.rooms),
            "lightning": spec.lightning is not None,
        }
        want = cast(dict[str, Any], case["expect"])
        diff = {k: (got[k], v) for k, v in want.items() if got[k] != v}
        out.append((cid, not diff, ", ".join(f"{k}: {g} != {w}" for k, (g, w) in diff.items()) or "ok"))
    return out


def main() -> int:
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "eval" / "nl" / "ref"
    results = check(folder)
    for cid, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {cid}: {detail}")
    passed = sum(ok for _, ok, _ in results)
    print(f"nl eval: {passed}/{len(results)}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
