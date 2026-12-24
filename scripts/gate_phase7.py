# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 7 gate: import and audit end to end on fixtures.

Own-DXF round trip of every sheet of both examples (en, tr); extraction counts on the synthetic
third-party fixture; draft spec validation and the confirmation gate; audit rows on the seeded
differences; determinism; writes evals/phase7_gate.json.
Usage: uv run python scripts/gate_phase7.py [--no-ci-check]
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

from gate_phase0 import ci_state, i18n_equal, run  # noqa: E402

from ampergate.calc import calculate  # noqa: E402
from ampergate.importer.diff import audit  # noqa: E402
from ampergate.importer.draft import build_draft  # noqa: E402
from ampergate.importer.dxf import read_dxf, round_trip_diff  # noqa: E402
from ampergate.importer.extract import extract  # noqa: E402
from ampergate.render.dxf import render_dxf  # noqa: E402
from ampergate.rules.builtin import canonical_json, run_checks  # noqa: E402
from ampergate.spec import load_spec  # noqa: E402
from ampergate.spec.edit import dump_yaml  # noqa: E402
from ampergate.spec.load import parse_spec  # noqa: E402
from tests.dxf_fixtures import riser_dxf  # noqa: E402
from tests.test_audit import confirmed  # noqa: E402
from tests.test_import_dxf import EXAMPLES, sheets  # noqa: E402

Item = dict[str, object]
EXPECTED_COUNTS = {
    "breaker": 4,
    "cable": 4,
    "length": 3,
    "panel": 2,
    "power": 3,
    "unknown": 2,
    "voltage_drop": 1,
}


def round_trip() -> list[Item]:
    items: list[Item] = []
    for ex in EXAMPLES:
        payload = canonical_json(load_spec(ex))
        bad: list[str] = []
        found = sheets(ex)
        for name, drawing in found:
            for lang in ("en", "tr"):
                sheet = read_dxf(render_dxf(drawing, lang, spec_json=payload))
                if round_trip_diff(drawing, sheet, lang) or sheet.spec_json != payload:
                    bad.append(f"{name}.{lang}")
        items.append(
            {
                "item": f"{ex.stem}: {len(found)} sheets x 2 languages read back with same texts, blocks, ids",
                "pass": not bad and len(found) > 20,
                "detail": ", ".join(bad),
            }
        )
    return items


def import_items(tmp: Path) -> list[Item]:
    text = riser_dxf()
    ext = extract(read_dxf(text))
    items: list[Item] = [
        {
            "item": "extraction counts on the synthetic third-party riser",
            "pass": ext.counts == EXPECTED_COUNTS,
            "detail": json.dumps(ext.counts, sort_keys=True),
        }
    ]
    d1 = build_draft(ext, name="fixture")
    d2 = build_draft(extract(read_dxf(riser_dxf())), name="fixture")
    try:
        spec = parse_spec(d1.spec)
        valid = len(spec.circuits) == 4 and len(spec.panels) == 2
    except Exception as err:
        valid, spec = False, None
        print(err)
    guessed = sum(s.confidence == "guessed" for s in d1.sources)
    items.append(
        {
            "item": "draft spec validates (2 panels, 4 circuits), sources per value, deterministic",
            "pass": valid and d1 == d2 and guessed > 0,
            "detail": json.dumps(d1.counts(), sort_keys=True),
        }
    )
    draft = tmp / "draft.yaml"
    draft.write_text(dump_yaml(d1.spec), encoding="utf-8")
    code_draft, _ = run("check", str(draft), "--out", str(tmp / "c1"))
    conf = tmp / "confirmed.yaml"
    conf.write_text(dump_yaml(confirmed()), encoding="utf-8")
    code_conf, _ = run("check", str(conf), "--out", str(tmp / "c2"))
    items.append(
        {
            "item": "check refuses the draft (exit 2) and runs on the confirmed spec",
            "pass": code_draft == 2 and code_conf in (0, 1),
            "detail": f"draft {code_draft}, confirmed {code_conf}",
        }
    )
    cspec = parse_spec(confirmed())
    calc = calculate(cspec)
    rows = audit(d1.stated, calc, run_checks(cspec, calc))
    compared = [r for r in rows if r.calculated is not None]
    differ = [r for r in compared if r.difference not in (None, 0)]
    again = audit(d2.stated, calc, run_checks(cspec, calc))
    items.append(
        {
            "item": "audit compares stated breaker, cable and voltage drop; seeded differences reported",
            "pass": len(compared) >= 6 and len(differ) >= 1 and rows == again,
            "detail": f"{len(rows)} rows, {len(compared)} compared, {len(differ)} differ",
        }
    )
    src = tmp / "riser.dxf"
    src.write_text(text, encoding="utf-8")
    code, _ = run("audit", str(src), "--spec", str(conf), "--out", str(tmp / "a"))
    files = sorted(p.name for p in (tmp / "a").iterdir()) if (tmp / "a").is_dir() else []
    items.append(
        {
            "item": "audit CLI writes JSON, AGD, SVG and XLSX",
            "pass": code == 0 and len(files) >= 4,
            "detail": ", ".join(files),
        }
    )
    return items


def main() -> int:
    started = time.perf_counter()
    items = round_trip()
    with tempfile.TemporaryDirectory() as tmp:
        items += import_items(Path(tmp))
    items.append(
        {
            "item": "extraction and audit on real third-party drawings",
            "pass": None,
            "detail": "synthetic fixture only; owner to supply real riser DXF files",
        }
    )
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    seconds = round(time.perf_counter() - started, 1)
    passed = all(i["pass"] is not False for i in items)
    result = {"gate": "phase-7", "result": "PASS" if passed else "FAIL", "items": items, "run_time_s": seconds}
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase7_gate.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 7 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
