# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 6 gate: agent interface end to end.

Describe every element of both examples; patch round trips; spec schema; the NL eval; every MCP
tool in process; fix plan coverage and the scripted fix loop over the seeded faults; writes
evals/phase6_gate.json. Usage: uv run python scripts/gate_phase6.py [--no-ci-check]
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

from eval_nl import check as nl_check  # noqa: E402
from gate_phase0 import ci_state, i18n_equal  # noqa: E402

from ampergate.calc import calculate  # noqa: E402
from ampergate.evaluate.fix import fix_loop, fix_plan, load_fixes, seeded_data  # noqa: E402
from ampergate.evaluate.seeded import Seed  # noqa: E402
from ampergate.mcp_server import TOOLS, handle  # noqa: E402
from ampergate.spec import load_spec  # noqa: E402
from ampergate.spec.edit import apply_edits, dump_yaml, element_calc, locate, parse_set  # noqa: E402
from ampergate.spec.load import parse_spec  # noqa: E402
from ampergate.spec.model import SpecFile  # noqa: E402

EXAMPLES = (ROOT / "examples" / "apartment-block.yaml", ROOT / "examples" / "apartment-block-tr.yaml")
Item = dict[str, object]


def _yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def describe_items() -> list[Item]:
    items: list[Item] = []
    for ex in EXAMPLES:
        data = _yaml(ex)
        spec = load_spec(ex)
        calc = calculate(spec)
        direct = [p.id for p in spec.panels if p.template is None]
        direct += [r.id for r in spec.rooms]
        direct += [e.id for e in (spec.earthing.electrodes if spec.earthing else [])]
        direct += ["lightning"] if spec.lightning is not None else []
        missing = [x for x in direct if not element_calc(calc, x)]
        located = 0
        for x in direct:
            locate(data, x)
            located += 1
        every = [c.id for c in spec.circuits] + [p.id for p in spec.panels]
        no_calc = [x for x in every if not element_calc(calc, x)]
        ok = not missing and not no_calc and located == len(direct)
        detail = f"{located} located, {len(every)} with calc; missing {missing + no_calc}"
        items.append({"item": f"{ex.stem}: describe every element (spec path and calc)", "pass": ok, "detail": detail})
        patched, again = apply_edits(data, [])
        same = again.model_dump() == spec.model_dump() and dump_yaml(patched) == dump_yaml(_yaml(ex))
        reread = parse_spec(yaml.safe_load(dump_yaml(patched))).model_dump() == spec.model_dump()
        items.append({"item": f"{ex.stem}: patch round trip unchanged and deterministic", "pass": same and reread})
    data = _yaml(EXAMPLES[0])
    _, spec = apply_edits(data, [parse_set("common-l1.length_m=33"), parse_set("r-office.count=7")])
    ok = next(c for c in spec.circuits if c.id == "common-l1").length_m == 33
    ok = ok and next(r for r in spec.rooms if r.id == "r-office").count == 7
    items.append({"item": "patch set on a circuit and a room is reflected in the spec", "pass": ok})
    return items


def schema_items() -> list[Item]:
    a = json.dumps(SpecFile.model_json_schema(), sort_keys=True)
    props = set(json.loads(a)["properties"])
    need = {"project", "supply", "panels", "panel_templates", "rooms", "earthing", "lightning", "compensation"}
    ok = need <= props and a == json.dumps(SpecFile.model_json_schema(), sort_keys=True)
    results = nl_check(ROOT / "eval" / "nl" / "ref")
    passed = sum(r[1] for r in results)
    return [
        {"item": "spec schema has every section and is deterministic", "pass": ok, "detail": ", ".join(sorted(props))},
        {"item": "NL eval reference specs", "pass": passed == len(results), "detail": f"{passed}/{len(results)}"},
    ]


def mcp_items(tmp: Path) -> list[Item]:
    ex = str(EXAMPLES[0])
    listed = handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    names = [t["name"] for t in listed["result"]["tools"]] if listed else []
    args: dict[str, dict[str, Any]] = {
        "validate": {"spec_path": ex},
        "check": {"spec_path": ex},
        "describe_element": {"spec_path": ex, "element": "main"},
        "patch_spec": {"spec_path": ex, "out_path": str(tmp / "p.yaml"), "set": ["lightning.mesh_m=10"]},
        "fix_plan": {"spec_path": ex},
        "spec_schema": {},
        "write_report": {"spec_path": ex, "out_dir": str(tmp / "report")},
    }
    failed: list[str] = []
    for name in TOOLS:
        res = handle(
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": name, "arguments": args[name]}}
        )
        if res is None or res["result"]["isError"]:
            failed.append(name)
    ok = names == list(TOOLS) and set(args) == set(TOOLS) and not failed
    return [{"item": f"MCP: {len(names)} tools listed and called in process", "pass": ok, "detail": f"failed {failed}"}]


def fix_items() -> list[Item]:
    folder = ROOT / "eval" / "seeded"
    covered, total, empty = 0, 0, []
    for path in sorted(folder.glob("*.yaml")):
        if path.name == "baseline.yaml":
            continue
        seed = Seed.model_validate(_yaml(path))
        if seed.expect.rule is None:
            continue
        total += 1
        plan = fix_plan(seeded_data(path, ROOT))
        hit = [i for i in plan if i.rule_id == seed.expect.rule and i.element_id == seed.expect.element]
        if hit and hit[0].candidates:
            covered += 1
        else:
            empty.append(path.stem)
    fixes = load_fixes(ROOT / "eval" / "fix" / "fixes.yaml")
    bad: list[str] = []
    for name, fix in fixes.items():
        result = fix_loop(seeded_data(folder / f"{name}.yaml", ROOT), [parse_set(s) for s in fix.set])
        if fix.finding not in result.resolved or result.introduced:
            bad.append(name)
    return [
        {
            "item": "fix plan names candidate fields for every seeded finding",
            "pass": covered == total and total > 0,
            "detail": f"{covered}/{total}; none for {empty}",
        },
        {
            "item": f"fix loop: {len(fixes)} scripted fixes resolve their finding, introduce none",
            "pass": not bad and len(fixes) >= 5,
            "detail": f"failed {bad}",
        },
    ]


def main() -> int:
    started = time.perf_counter()
    items = describe_items() + schema_items()
    with tempfile.TemporaryDirectory() as tmp:
        items += mcp_items(Path(tmp))
    items += fix_items()
    items.append(
        {
            "item": "NL-to-spec with a live model",
            "pass": None,
            "detail": "not run: no model call in CI (D-058); reference specs written by the agent",
        }
    )
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    seconds = round(time.perf_counter() - started, 1)
    passed = all(i["pass"] is not False for i in items)
    result = {"gate": "phase-6", "result": "PASS" if passed else "FAIL", "items": items, "run_time_s": seconds}
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase6_gate.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    failed = [i["item"] for i in items if i["pass"] is False]
    tail = f"; failed: {failed}" if failed else ""
    print(f"phase 6 gate: {result['result']} ({len(items)} items, {seconds} s){tail}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
