# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 4 gate: lighting, lightning protection and the calculation report end to end.

Runs both examples through check, lightning, tables and report in en and tr, twice; recomputes
the hand cases; runs the seeded-fault evaluation; writes evals/phase4_gate.json.
Usage: uv run python scripts/gate_phase4.py [--no-ci-check]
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

import openpyxl  # noqa: E402
from gate_phase0 import ci_state, i18n_equal, run  # noqa: E402
from gate_phase1 import dxf_audit_ok  # noqa: E402

from ampergate.calc import calculate  # noqa: E402
from ampergate.evaluate.seeded import evaluate_all  # noqa: E402
from ampergate.spec import load_spec  # noqa: E402

EXAMPLES = (ROOT / "examples" / "apartment-block.yaml", ROOT / "examples" / "apartment-block-tr.yaml")
PHASE4_RULES = ("AG-LUX-001", "AG-LUX-002", "AG-LPS-001", "AG-LPS-002")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def one_pass(out: Path) -> tuple[list[dict[str, object]], dict[str, str]]:
    items: list[dict[str, object]] = []

    def item(name: str, ok: bool | None, detail: str = "") -> None:
        items.append({"item": name, "pass": ok, "detail": detail})

    for ex in EXAMPLES:
        tag = ex.stem
        base = out / tag
        code, _ = run("check", str(ex), "--out", str(base / "check"))
        calc = json.loads((base / "check" / "calc.json").read_text(encoding="utf-8"))
        item(
            f"{tag}: check runs, calc has lighting and lightning",
            code in (0, 1) and bool(calc.get("lighting")) and bool(calc.get("lightning")),
        )
        code, _ = run("lightning", str(ex), "--out", str(base / "lightning"))
        code2, text = run("describe", str(base / "lightning" / "lightning.agd.json"), "--spec", str(ex))
        wanted = ("refs not in spec: none", "inside sheet: yes", "text over box: none")
        item(
            f"{tag}: lightning drawing written, describe clean",
            code == 0 and code2 == 0 and all(w in text for w in wanted),
        )
        for lang in ("en", "tr"):
            code, _ = run("tables", str(ex), "--lang", lang, "--out", str(base / f"tables-{lang}"))
            names = {p.name for p in (base / f"tables-{lang}").glob("*.agd.json")}
            ok = code == 0 and "lighting-1.agd.json" in names and "lightning-1.agd.json" in names
            item(f"{tag}: tables {lang} include lighting and lightning", ok)
            code, _ = run("report", str(ex), "--lang", lang, "--out", str(base / f"report-{lang}"))
            xlsx = base / f"report-{lang}" / f"report.{lang}.xlsx"
            html = base / f"report-{lang}" / f"report.{lang}.html"
            sheets = openpyxl.load_workbook(io.BytesIO(xlsx.read_bytes())).sheetnames if xlsx.is_file() else []
            ok = code == 0 and html.is_file() and len(sheets) >= 9
            item(f"{tag}: report {lang} written (HTML, XLSX with at least 9 sheets)", ok, f"{len(sheets)} sheets")
    files = sorted(p for p in out.rglob("*") if p.is_file())
    dxfs = [p for p in files if p.suffix == ".dxf"]
    bad = [p.name for p in dxfs if not dxf_audit_ok(p)]
    item(f"DXF audit clean ({len(dxfs)} files)", not bad and len(dxfs) > 0, ", ".join(bad))
    return items, {str(p.relative_to(out)): sha(p) for p in files}


def hand_cases() -> list[dict[str, object]]:
    calc = calculate(load_spec(EXAMPLES[0]))
    assert calc.lighting is not None and calc.lightning is not None
    office = calc.lighting.rooms["r-office"]
    lps = calc.lightning
    return [
        {
            "item": "hand case: office 6 x 4 m, k 1.17, UF 0.527, 8 luminaires, 506 lx",
            "pass": office.count == 8 and round(office.achieved_lux) == 506 and round(office.utilisation, 3) == 0.527,
            "detail": f"N {office.count}, E {office.achieved_lux:.1f} lx, UF {office.utilisation:.4f}",
        },
        {
            "item": "hand case: roof 20 x 15 m, spacing 15 m -> 5 down conductors; mesh 15 m -> 85 m roof conductor",
            "pass": lps.required_down == 5 and lps.roof_conductor_m == 85 and lps.down_conductor_m == 75,
            "detail": f"{lps.required_down}, {lps.roof_conductor_m} m, {lps.down_conductor_m} m",
        },
    ]


def main() -> int:
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        items, first = one_pass(Path(a))
        _, second = one_pass(Path(b))
    items.append({"item": f"all {len(first)} outputs identical across two runs", "pass": first == second, "detail": ""})
    items += hand_cases()
    listed, found, seeds = evaluate_all(ROOT / "eval" / "seeded", ROOT)
    detected = sum(s.detected for s in seeds)
    fps = sum(len(s.false_positives) for s in seeds)
    new = [s.name for s in seeds if s.expected.split(" ")[0] in PHASE4_RULES]
    items.append(
        {
            "item": "seeded faults incl. lighting/lightning: all detected, no false positives",
            "pass": detected == len(seeds) and fps == 0 and listed == found and len(new) >= 4,
            "detail": f"{detected}/{len(seeds)} detected, {fps} false positives, {len(new)} phase 4 seeds",
        }
    )
    items.append(
        {
            "item": "design values and formulas confirmed by the owner",
            "pass": None,
            "detail": "lumen-method reference, required lux, protection-level values all unverified (D-043, D-052)",
        }
    )
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    seconds = round(time.perf_counter() - started, 1)
    passed = all(i["pass"] is not False for i in items)
    result = {
        "gate": "phase-4",
        "result": "PASS" if passed else "FAIL",
        "items": items,
        "output_files": len(first),
        "run_time_s": seconds,
    }
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase4_gate.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 4 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
