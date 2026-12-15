# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 0 gate: run the pipeline end to end twice and write evals/phase0_gate.json.

Usage: uv run python scripts/gate_phase0.py [--no-ci-check]
Exit 0 when every item passes.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "apartment-block.yaml"
GOLDEN = ROOT / "tests" / "golden"
SAMPLE = GOLDEN / "sample.agd.json"


def run(*args: str) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, "-m", "ampergate", *args], capture_output=True, text=True, cwd=ROOT)
    return proc.returncode, proc.stdout + proc.stderr


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def one_pass(out: Path) -> tuple[list[dict[str, object]], dict[str, str]]:
    items: list[dict[str, object]] = []

    def item(name: str, ok: bool, detail: str = "") -> None:
        items.append({"item": name, "pass": ok, "detail": detail})

    code, text = run("validate", str(EXAMPLE))
    item("validate example exits 0", code == 0 and text.strip() == "ok: 13 panels, 75 circuits", text.strip())
    broken = out / "broken.yaml"
    broken.write_text("project: {}\n", encoding="utf-8")
    code, _ = run("validate", str(broken))
    item("validate broken spec exits 2", code == 2)
    code, _ = run("calc", str(EXAMPLE), "--out", str(out / "calc"))
    item("calc exits 0", code == 0)
    for lang in ("en", "tr"):
        code, _ = run("check", str(EXAMPLE), "--lang", lang, "--out", str(out / f"check-{lang}"))
        item(f"check {lang} exits 0", code == 0)
        code, _ = run("render", str(SAMPLE), "--lang", lang, "--out", str(out / "render"))
        item(f"render sample {lang} exits 0", code == 0)
    code, text = run("describe", str(SAMPLE), "--spec", str(EXAMPLE))
    item("describe sample exits 0 within 40 lines", code == 0 and len(text.splitlines()) <= 40)
    files = {
        "calc.json": out / "calc" / "calc.json",
        "findings.json": out / "check-en" / "findings.json",
        "summary.en.txt": out / "check-en" / "summary.txt",
        "summary.tr.txt": out / "check-tr" / "summary.txt",
        "sample.en.svg": out / "render" / "sample.en.svg",
        "sample.tr.svg": out / "render" / "sample.tr.svg",
    }
    golden = {
        "calc.json": "apartment-block.calc.json",
        "findings.json": "apartment-block.findings.json",
        "summary.en.txt": "apartment-block.summary.en.txt",
        "summary.tr.txt": "apartment-block.summary.tr.txt",
        "sample.en.svg": "sample.en.svg",
        "sample.tr.svg": "sample.tr.svg",
    }
    hashes = {name: sha(path) if path.exists() else "missing" for name, path in files.items()}
    for name, gold in golden.items():
        item(f"{name} equals golden", hashes[name] == sha(GOLDEN / gold))
    return items, hashes


def i18n_equal() -> tuple[bool, str]:
    sys.path.insert(0, str(ROOT))
    from ampergate.i18n import placeholders, strings

    en, tr = strings("en"), strings("tr")
    same = set(en) == set(tr) and all(placeholders(en[k]) == placeholders(tr[k]) for k in en)
    return same, f"{len(en)} keys"


def ci_state(skip: bool) -> tuple[bool | None, str]:
    if skip or os.environ.get("CI"):
        return None, "not checked (running in CI or --no-ci-check)"
    try:
        proc = subprocess.run(
            [
                *("gh", "run", "list", "--branch", "main", "--status", "completed"),
                *("--limit", "1", "--json", "conclusion,headSha"),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None, "not checked (gh unavailable)"
    if proc.returncode != 0:
        return None, "not checked (gh failed)"
    runs = json.loads(proc.stdout or "[]")
    if not runs:
        return None, "not checked (no runs)"
    last = runs[0]
    return last["conclusion"] == "success", f"last completed run on main: {last['conclusion']} {last['headSha'][:7]}"


def main() -> int:
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        items, first = one_pass(Path(a))
        _, second = one_pass(Path(b))
    seconds = round(time.perf_counter() - started, 1)
    items.append({"item": "outputs identical across two runs", "pass": first == second, "detail": ""})
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    passed = all(i["pass"] is not False for i in items)
    result = {
        "gate": "phase-0",
        "result": "PASS" if passed else "FAIL",
        "items": items,
        "hashes": first,
        "run_time_s_two_passes": seconds,
    }
    (ROOT / "evals").mkdir(exist_ok=True)
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    (ROOT / "evals" / "phase0_gate.json").write_text(text, encoding="utf-8")
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 0 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
