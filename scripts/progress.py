#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Compact progress summary for reports and handoffs (stdlib only).

Reads docs/STATUS.md, docs/DECISIONS.md, docs/reports/ and git history and
prints a short, token-friendly summary. Pass --tests to also count tests
(runs `uv run pytest --collect-only -q`).
"""

from __future__ import annotations

import argparse
import re
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS = ROOT / "docs" / "STATUS.md"
DECISIONS = ROOT / "docs" / "DECISIONS.md"
REPORTS = ROOT / "docs" / "reports"

ROW = re.compile(r"^\|\s*\[(?P<step>[^\]]+)\]\([^)]*\)\s*\|\s*(?P<state>[^|]+?)\s*\|\s*(?P<commit>[^|]*?)\s*\|")


def run(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False).stdout.strip()
    except OSError:
        return ""


def steps() -> list[tuple[str, str, str]]:
    if not STATUS.exists():
        return []
    out = []
    for line in STATUS.read_text(encoding="utf-8").splitlines():
        m = ROW.match(line)
        if m:
            state = m["state"].split("(")[0].strip()
            out.append((m["step"], state, m["commit"].strip()))
    return out


def field(label: str) -> str:
    if not STATUS.exists():
        return "?"
    m = re.search(rf"\*\*{re.escape(label)}:\*\*\s*(.+)", STATUS.read_text(encoding="utf-8"))
    return m.group(1).strip() if m else "?"


def decisions() -> list[str]:
    if not DECISIONS.exists():
        return []
    return [
        line.split("|")[1].strip()
        for line in DECISIONS.read_text(encoding="utf-8").splitlines()
        if re.match(r"^\|\s*D-\d+", line)
    ]


def last_report() -> Path | None:
    if not REPORTS.exists():
        return None

    def key(p: Path) -> tuple[str, int, bool]:
        """Date, phase number, phase-end after interim (names differ: phase-9-..., phase10-...)."""
        phase = re.search(r"phase-?(\d+)", p.name)
        return p.name[:10], int(phase.group(1)) if phase else -1, "phase-end" in p.name

    return max(REPORTS.glob("20*.md"), key=key, default=None)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tests", action="store_true", help="count collected tests via uv/pytest")
    args = ap.parse_args()

    rows = steps()
    counts = Counter(state for _, state, _ in rows)
    rep = last_report()
    since = rep.name[:10] if rep else None

    print("== ampergate progress ==")
    print(f"Next step: {field('Next step')}")
    print(f"Report counter: {field('Report counter')}")
    print("Steps: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())) + f" (total {len(rows)})")
    for step, state, commit in rows:
        if state in ("done", "partial", "skipped"):
            print(f"  - {step}: {state} {commit}")
    dec = decisions()
    print(f"Decisions: {len(dec)} (last: {dec[-1] if dec else '-'})")
    print(f"Last report: {rep.relative_to(ROOT) if rep else 'none'}")

    log_args = ["git", "log", "--oneline", "--no-merges"]
    if since:
        log_args.append(f"--since={since}")
    commits = [c for c in run(log_args).splitlines() if c]
    print(f"Commits (since last report): {len(commits)}")
    for c in commits[:8]:
        print(f"  {c[:90]}")
    stat = run(["git", "diff", "--shortstat", f"HEAD~{len(commits)}", "HEAD"]) if 0 < len(commits) < 500 else ""
    if stat:
        print(f"Changes: {stat}")

    evals = sorted((ROOT / "eval" / "reports").glob("*.md")) if (ROOT / "eval" / "reports").exists() else []
    print(f"Last eval report: {evals[-1].relative_to(ROOT) if evals else 'none'}")

    if args.tests:
        out = run(["uv", "run", "pytest", "--collect-only", "-q"])
        last = out.splitlines()[-1] if out else "pytest could not run"
        print(f"Tests: {last}")


if __name__ == "__main__":
    main()
