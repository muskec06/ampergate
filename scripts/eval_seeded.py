# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Run the seeded-fault evaluation and write eval/reports/<date>-seeded.md.

Usage: uv run python scripts/eval_seeded.py [--date YYYY-MM-DD]; exit 1 when a seed is missed,
has a false positive or the baseline differs.
"""

from __future__ import annotations

import argparse
import datetime
from pathlib import Path

from ampergate.evaluate.seeded import evaluate_all, report_md

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    args = ap.parse_args()
    listed, found, seeds = evaluate_all(ROOT / "eval" / "seeded", ROOT)
    out = ROOT / "eval" / "reports" / f"{args.date}-seeded.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report_md(args.date, listed, found, seeds), encoding="utf-8")
    bad = listed != found or any(not s.detected or s.false_positives for s in seeds)
    print(f"seeded: {sum(s.detected for s in seeds)}/{len(seeds)} detected, {'FAIL' if bad else 'OK'} -> {out}")
    for s in seeds:
        if not s.detected or s.false_positives:
            print(f"  {s.name}: expected {s.expected}; new {s.new_results}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
