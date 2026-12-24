# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Fix hints, fix plan and the fix loop on seeded faults."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import BaseModel
from typer.testing import CliRunner

from ampergate.cli import app
from ampergate.evaluate.fix import fix_loop, fix_plan, load_hints
from ampergate.evaluate.seeded import Seed, apply_patch
from ampergate.rules import builtin
from ampergate.spec import model
from ampergate.spec.edit import dump_yaml, parse_set

ROOT = Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "apartment-block.yaml"
MODELS: dict[str, type[BaseModel]] = {
    "circuit": model.CircuitEntry,
    "panel": model.PanelEntry,
    "room": model.Room,
    "electrode": model.Electrode,
    "lightning": model.Lightning,
    "document": model.Document,
    "compensation": model.Compensation,
    "site": model.Site,
    "earthing": model.Earthing,
    "project": model.Project,
}


def _has(cls: type[BaseModel], dotted: str) -> bool:
    head, _, rest = dotted.partition(".")
    if head not in cls.model_fields:
        return False
    if not rest:
        return True
    sub = next((a for a in getattr(cls.model_fields[head].annotation, "__args__", ()) if isinstance(a, type)), None)
    sub = sub or cls.model_fields[head].annotation
    return isinstance(sub, type) and issubclass(sub, BaseModel) and _has(sub, rest)


def test_hints_cover_rules_and_name_real_fields() -> None:
    hints = load_hints()
    rule_ids = set(re.findall(r'"(AG-[A-Z]+-\d{3})"', Path(builtin.__file__).read_text(encoding="utf-8")))
    assert rule_ids <= set(hints), rule_ids - set(hints)
    for rule, items in hints.items():
        for h in items:
            for f in h.fields:
                assert _has(MODELS[h.kind], f), (rule, h.kind, f)


def _seeded(name: str) -> Any:
    seed = Seed.model_validate(yaml.safe_load((ROOT / "eval" / "seeded" / f"{name}.yaml").read_text(encoding="utf-8")))
    data = copy.deepcopy(yaml.safe_load((ROOT / seed.base).read_text(encoding="utf-8")))
    for p in seed.patch:
        apply_patch(data, p)
    return data


FIXES = {
    "too-few-down-conductors": ("AG-LPS-001 lightning", ["lightning.down_conductors=5"]),
    "wide-roof-mesh": ("AG-LPS-002 lightning", ["lightning.mesh_m=10"]),
    "long-final-circuit": ("AG-VD-001 common-l1", ["common-l1.length_m=25"]),
    "too-few-luminaires": ("AG-LUX-001 r-office", ["r-office.count=null"]),
    "enclosure-too-small": ("AG-ENC-002 main", ["main.enclosure=null"]),
    "undersized-cable": ("AG-SEL-002 common-pump", ["common-pump.cable=null"]),
    "oversized-breaker": ("AG-SEL-002 common-s1", ["common-s1.breaker=null"]),
}


@pytest.mark.parametrize("name", sorted(FIXES))
def test_fix_loop_on_seeds(name: str) -> None:
    key, sets = FIXES[name]
    data = _seeded(name)
    rule, element = key.split()
    plan = [i for i in fix_plan(data) if i.rule_id == rule and i.element_id == element]
    assert plan and plan[0].candidates
    field = sets[0].split("=")[0]
    assert field in [c.target for c in plan[0].candidates]
    result = fix_loop(data, [parse_set(s) for s in sets])
    assert key in result.resolved
    assert result.introduced == []


def test_template_instance_candidates() -> None:
    data = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    data["panel_templates"]["flat"]["circuits"][0]["length_m"] = 400  # flat l1 circuits now fail AG-VD-001
    item = next(i for i in fix_plan(data) if i.rule_id == "AG-VD-001" and i.element_id.startswith("floor1-"))
    assert item.element_id.endswith("-l1")
    assert {c.via_template for c in item.candidates} == {"flat"}
    assert f"{item.element_id}.length_m" in [c.target for c in item.candidates]


def test_cli(tmp_path: Path) -> None:
    runner = CliRunner()
    res = runner.invoke(app, ["fix-plan", str(EXAMPLE)])
    assert res.exit_code == 0, res.output
    assert {i["rule_id"] for i in json.loads(res.output)} == {"AG-BAL-001"}
    faulty = tmp_path / "f.yaml"
    faulty.write_text(dump_yaml(_seeded("wide-roof-mesh")), encoding="utf-8")
    res = runner.invoke(app, ["fix-loop", str(faulty), "--set", "lightning.mesh_m=10"])
    assert res.exit_code == 0, res.output
    assert json.loads(res.output)["resolved"] == ["AG-LPS-002 lightning"]
    assert yaml.safe_load(faulty.read_text(encoding="utf-8"))["lightning"]["mesh_m"] == 20
