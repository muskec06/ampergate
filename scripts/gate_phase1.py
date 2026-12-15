# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 1 gate: riser diagram, load schedule and voltage-drop table end to end.

Runs the example through validate, calc, check, riser and tables in en and tr, twice;
writes evals/phase1_gate.json. Usage: uv run python scripts/gate_phase1.py [--no-ci-check]
"""

from __future__ import annotations

import hashlib
import io
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

from gate_phase0 import ci_state, i18n_equal, run  # noqa: E402

EXAMPLE = ROOT / "examples" / "apartment-block.yaml"
GOLDEN = ROOT / "tests" / "golden"
REFERENCE = ROOT / "examples" / "reference"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dxf_audit_ok(path: Path) -> bool:
    import ezdxf

    doc = ezdxf.read(io.StringIO(path.read_text(encoding="utf-8")))  # pyright: ignore
    auditor = doc.audit()
    return not auditor.has_errors


def one_pass(out: Path) -> tuple[list[dict[str, object]], dict[str, str]]:
    items: list[dict[str, object]] = []

    def item(name: str, ok: bool, detail: str = "") -> None:
        items.append({"item": name, "pass": ok, "detail": detail})

    code, text = run("validate", str(EXAMPLE))
    item("validate exits 0", code == 0, text.strip())
    code, _ = run("calc", str(EXAMPLE), "--out", str(out / "calc"))
    item("calc exits 0", code == 0)
    for lang in ("en", "tr"):
        code, _ = run("check", str(EXAMPLE), "--lang", lang, "--out", str(out / f"check-{lang}"))
        item(f"check {lang} exits 0", code == 0)
        code, _ = run("tables", str(EXAMPLE), "--lang", lang, "--out", str(out / f"tables-{lang}"))
        item(f"tables {lang} exits 0", code == 0)
    code, _ = run("riser", str(EXAMPLE), "--out", str(out / "riser"))
    item("riser exits 0", code == 0)
    code, text = run("describe", str(out / "riser" / "riser.agd.json"), "--spec", str(EXAMPLE))
    wanted = ("refs not in spec: none", "inside sheet: yes", "text over box: none")
    ok = code == 0 and all(w in text for w in wanted)
    item("riser describe: refs, sheet, text boxes", ok)
    files = sorted(p for p in out.rglob("*") if p.is_file())
    dxfs = [p for p in files if p.suffix == ".dxf"]
    bad = [p.name for p in dxfs if not dxf_audit_ok(p)]
    item(f"DXF audit clean ({len(dxfs)} files)", not bad and len(dxfs) > 0, ", ".join(bad))
    golden = {
        "calc/calc.json": "apartment-block.calc.json",
        "check-en/findings.json": "apartment-block.findings.json",
        "check-en/summary.txt": "apartment-block.summary.en.txt",
        "check-tr/summary.txt": "apartment-block.summary.tr.txt",
        "riser/riser.agd.json": "apartment-block.riser.agd.json",
        "riser/riser.en.svg": "apartment-block.riser.en.svg",
        "riser/riser.tr.svg": "apartment-block.riser.tr.svg",
        "tables-tr/load-schedule-1.agd.json": "apartment-block.load-schedule-1.agd.json",
        "tables-tr/voltage-drop-1.agd.json": "apartment-block.voltage-drop-1.agd.json",
    }
    for rel, gold in golden.items():
        p = out / rel
        item(f"{rel} equals golden", p.exists() and sha(p) == sha(GOLDEN / gold))
    hashed = {
        "riser/riser.en.dxf": "apartment-block.riser.en.dxf.sha256",
        "riser/riser.tr.dxf": "apartment-block.riser.tr.dxf.sha256",
        "tables-tr/tables.tr.xlsx": "apartment-block.tables.tr.xlsx.sha256",
    }
    for rel, gold in hashed.items():
        p = out / rel
        expected = (GOLDEN / gold).read_text(encoding="utf-8").strip()
        item(f"{rel} equals golden hash", p.exists() and sha(p) == expected)
    hashes = {str(p.relative_to(out)): sha(p) for p in files}
    return items, hashes


def main() -> int:
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        items, first = one_pass(Path(a))
        _, second = one_pass(Path(b))
    seconds = round(time.perf_counter() - started, 1)
    items.append({"item": f"all {len(first)} outputs identical across two runs", "pass": first == second, "detail": ""})
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    has_ref = REFERENCE.is_dir() and any(REFERENCE.iterdir())
    items.append(
        {
            "item": "reference project compared",
            "pass": None,
            "detail": "reference spec present" if has_ref else "synthetic only: no approved reference project supplied",
        }
    )
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    passed = all(i["pass"] is not False for i in items)
    result = {
        "gate": "phase-1",
        "result": "PASS" if passed else "FAIL",
        "items": items,
        "output_files": len(first),
        "run_time_s_two_passes": seconds,
    }
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase1_gate.json").write_text(text, encoding="utf-8")
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 1 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
