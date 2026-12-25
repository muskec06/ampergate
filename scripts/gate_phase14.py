# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 14 gate: project document set end to end.

Sheet counts and numbering for both examples, the set written twice with identical bytes, set PDF
structure (xref offsets, page count, outline), manifest hashes, cover describe; writes
evals/phase14_gate.json.
Usage: uv run python scripts/gate_phase14.py [--no-ci-check]
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

from gate_phase0 import ci_state, i18n_equal, run  # noqa: E402

from ampergate.calc import calculate  # noqa: E402
from ampergate.drawing import describe, read_agd  # noqa: E402
from ampergate.layout.sheetset import build_set  # noqa: E402
from ampergate.spec import load_spec  # noqa: E402

EXAMPLES = {"apartment-block": 46, "substation-office": 17}
Item = dict[str, object]


def _pdf_ok(pdf: bytes, pages: int) -> bool:
    start = int(re.findall(rb"startxref\n(\d+)", pdf)[-1])
    offsets = re.findall(rb"(\d{10}) 00000 n ", pdf[start:])
    xref = all(pdf[int(o) :].startswith(f"{i} 0 obj".encode()) for i, o in enumerate(offsets, start=1))
    return xref and f"/Count {pages} >>".encode() in pdf and b"/Outlines" in pdf


def numbering() -> list[Item]:
    items: list[Item] = []
    for name, count in EXAMPLES.items():
        spec = load_spec(ROOT / "examples" / f"{name}.yaml")
        sheets = build_set(spec, calculate(spec))
        numbers = [s.number for s in sheets]
        items.append(
            {
                "item": f"{name}: {count} sheets numbered E-01..E-{count:02d}, cover first",
                "pass": len(sheets) == count
                and numbers == [f"E-{i:02d}" for i in range(1, count + 1)]
                and sheets[0].key == "cover",
            }
        )
    return items


def set_items(tmp: Path) -> list[Item]:
    example = ROOT / "examples" / "apartment-block.yaml"
    digests: list[dict[str, str]] = []
    for n in (1, 2):
        out = tmp / f"run{n}"
        code, _ = run("project-set", str(example), "--out", str(out))
        if code != 0:
            return [{"item": "project-set command", "pass": False, "detail": f"exit {code}"}]
        digests.append({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir())})
    out = tmp / "run1"
    doc = json.loads((out / "set.json").read_text(encoding="utf-8"))
    entries = [*doc["pdf"], *(f for s in doc["sheets"] for f in s["files"])]
    hashes = all(digests[0][e["file"]] == e["sha256"] for e in entries)
    pdfs = all(_pdf_ok((out / f"set.{c}.pdf").read_bytes(), 46) for c in ("en", "tr"))
    cover = describe(read_agd(out / "E-01-cover.agd.json"))
    return [
        {
            "item": f"set: {len(digests[0])} files identical across two runs",
            "pass": digests[0] == digests[1] and len(digests[0]) == 46 * 5 + 3,
        },
        {"item": f"manifest sha256 match ({len(entries)} files)", "pass": hashes},
        {"item": "set PDFs (en, tr): xref offsets, 46 pages, outline", "pass": pdfs},
        {
            "item": "cover describe clean",
            "pass": "inside sheet: yes" in cover and "text over box: none" in cover,
        },
    ]


def main() -> int:
    started = time.perf_counter()
    items = numbering()
    with tempfile.TemporaryDirectory() as tmp:
        items += set_items(Path(tmp))
    items.append(
        {
            "item": "title block and sheet numbering format of the distribution company",
            "pass": None,
            "detail": "draft template (D-043); owner to confirm numbering and set contents",
        }
    )
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    seconds = round(time.perf_counter() - started, 1)
    passed = all(i["pass"] is not False for i in items)
    result = {"gate": "phase-14", "result": "PASS" if passed else "FAIL", "items": items, "run_time_s": seconds}
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase14_gate.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 14 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
