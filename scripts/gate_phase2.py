# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 2 gate: rule profiles in use end to end.

Runs the Turkish example (tr-interior profile, TR demand rules, bedas template) through
validate, check, riser and tables in en and tr, twice; runs the seeded-fault evaluation; counts
verified/unverified rules per profile; writes evals/phase2_gate.json.
Usage: uv run python scripts/gate_phase2.py [--no-ci-check]
"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

from gate_phase0 import ci_state, i18n_equal, run  # noqa: E402
from gate_phase1 import dxf_audit_ok  # noqa: E402

from ampergate.evaluate.seeded import evaluate_all  # noqa: E402
from ampergate.rules.profile import load_profile  # noqa: E402

EXAMPLE = ROOT / "examples" / "apartment-block-tr.yaml"
PROFILES = ("none", "illustrative", "tr-interior")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def one_pass(out: Path) -> tuple[list[dict[str, object]], dict[str, str]]:
    items: list[dict[str, object]] = []

    def item(name: str, ok: bool | None, detail: str = "") -> None:
        items.append({"item": name, "pass": ok, "detail": detail})

    code, text = run("validate", str(EXAMPLE))
    item("TR example validates", code == 0, text.strip())
    for lang in ("en", "tr"):
        # check exits 1 when it reports errors; the TR limits are stricter than the illustrative cables
        code, _ = run("check", str(EXAMPLE), "--lang", lang, "--out", str(out / f"check-{lang}"))
        findings = out / f"check-{lang}" / "findings.json"
        item(f"check {lang} runs and writes findings", code in (0, 1) and findings.exists())
        code, _ = run("tables", str(EXAMPLE), "--lang", lang, "--out", str(out / f"tables-{lang}"))
        item(f"tables {lang} exits 0", code == 0)
    data = json.loads((out / "check-en" / "findings.json").read_text(encoding="utf-8"))
    rep = data.get("report", data)
    prof = rep.get("rule_profile") or {}
    item("findings name the tr-interior profile", prof.get("name") == "tr-interior", json.dumps(prof, sort_keys=True))
    fs = rep["findings"]
    from_profile = [f for f in fs if f.get("limit_origin") == "profile"]
    item(
        "profile findings are cited and flagged unverified",
        bool(from_profile) and all(f["source"] and f["verified"] is False for f in from_profile),
        f"{len(from_profile)} of {len(fs)} findings use a profile limit",
    )
    calc = json.loads((out / "check-en" / "calc.json").read_text(encoding="utf-8"))
    rules = sorted({p.get("demand_rule") for p in calc["panels"].values() if p.get("demand_rule")})
    item("TR demand rules used", rules == ["TR-DEM-BUILDING", "TR-DEM-FLAT"], ", ".join(rules))
    code, _ = run("riser", str(EXAMPLE), "--out", str(out / "riser"))
    item("riser exits 0", code == 0)
    code, text = run("describe", str(out / "riser" / "riser.agd.json"), "--spec", str(EXAMPLE))
    wanted = ("refs not in spec: none", "inside sheet: yes", "text over box: none")
    item("riser describe: refs, sheet, text boxes", code == 0 and all(w in text for w in wanted))
    files = sorted(p for p in out.rglob("*") if p.is_file())
    dxfs = [p for p in files if p.suffix == ".dxf"]
    bad = [p.name for p in dxfs if not dxf_audit_ok(p)]
    item(f"DXF audit clean ({len(dxfs)} files)", not bad and len(dxfs) > 0, ", ".join(bad))
    return items, {str(p.relative_to(out)): sha(p) for p in files}


def main() -> int:
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        items, first = one_pass(Path(a))
        _, second = one_pass(Path(b))
    items.append({"item": f"all {len(first)} outputs identical across two runs", "pass": first == second, "detail": ""})
    listed, found, seeds = evaluate_all(ROOT / "eval" / "seeded", ROOT)
    detected = sum(s.detected for s in seeds)
    fps = sum(len(s.false_positives) for s in seeds)
    items.append(
        {
            "item": "seeded faults: all detected, no false positives, baseline as listed",
            "pass": detected == len(seeds) and fps == 0 and listed == found,
            "detail": f"{detected}/{len(seeds)} detected, {fps} false positives",
        }
    )
    counts = {}
    for name in PROFILES:
        verified, total = load_profile(name).counts()
        counts[name] = {"verified": verified, "total": total}
    tr = counts["tr-interior"]
    items.append(
        {
            "item": "rules verified by the owner (tr-interior)",
            "pass": None,
            "detail": f"{tr['verified']}/{tr['total']} verified; owner confirms at the end (D-043)",
        }
    )
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    items.append(
        {
            "item": "first audit of a real project",
            "pass": None,
            "detail": "deferred: no approved project supplied (step 05)",
        }
    )
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    seconds = round(time.perf_counter() - started, 1)
    passed = all(i["pass"] is not False for i in items)
    result = {
        "gate": "phase-2",
        "result": "PASS" if passed else "FAIL",
        "items": items,
        "rule_counts": counts,
        "output_files": len(first),
        "run_time_s": seconds,
    }
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase2_gate.json").write_text(text, encoding="utf-8")
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 2 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
