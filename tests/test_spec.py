# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest
import yaml

from ampergate.spec import Spec, SpecError, load_spec, parse_spec

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def base() -> dict[str, Any]:
    return {
        "project": {"name": "T", "profile": "none", "power_factor": 0.9},
        "supply": {"voltage_v": 400, "phases": 3, "system": "TN-S"},
        "panel_templates": {
            "flat": {
                "name": "Flat",
                "feeder": {"length_m": 10},
                "circuits": [{"id": "l1", "kind": "lighting", "power_w": 500}],
            }
        },
        "panels": [
            {"id": "main", "name": "Main"},
            {"id": "f", "template": "flat", "parent": "main", "count": 2},
        ],
    }


def errors(data: dict[str, Any]) -> list[str]:
    with pytest.raises(SpecError) as info:
        parse_spec(data)
    return info.value.lines


def test_example_loads() -> None:
    spec = load_spec(EXAMPLE)
    assert len(spec.panels) == 13
    assert spec.panel("floor3-2").parent == "main"
    assert spec.panel("lift").declared_power_w == 7500
    assert spec.panel("floor1-1").feeder is not None


def test_base_expands() -> None:
    spec = parse_spec(base())
    assert [p.id for p in spec.panels] == ["main", "f-1", "f-2"]
    assert [c.id for c in spec.circuits] == ["f-1-l1", "f-2-l1"]
    assert spec.circuits[0].panel_id == "f-1"


def test_expansion_deterministic() -> None:
    a = parse_spec(base()).model_dump_json()
    b = parse_spec(base()).model_dump_json()
    assert a == b


def test_ids_stable_when_flat_added() -> None:
    before = parse_spec(base())
    data = base()
    data["panels"][1]["count"] = 3
    after = parse_spec(data)

    def dump(spec: Spec) -> dict[str, str]:
        return {p.id: p.model_dump_json() for p in spec.panels}

    old, new = dump(before), dump(after)
    assert set(old) < set(new)
    assert all(new[k] == v for k, v in old.items())


def test_explicit_ids() -> None:
    data = base()
    data["panels"][1] = {"id": "f", "template": "flat", "parent": "main", "ids": ["d1", "d2"]}
    assert [p.id for p in parse_spec(data).panels] == ["main", "d1", "d2"]


def test_instance_feeder_override() -> None:
    data = base()
    data["panels"][1]["feeder"] = {"length_m": 25}
    feeder = parse_spec(data).panels[1].feeder
    assert feeder is not None and feeder.length_m == 25


def mutate(path: str, value: Any) -> dict[str, Any]:
    data = copy.deepcopy(base())
    node: Any = data
    parts = path.split("/")
    for p in parts[:-1]:
        node = node[int(p)] if p.isdigit() else node[p]
    last = parts[-1]
    if value is DELETE:
        del node[last]
    elif last.isdigit():
        node[int(last)] = value
    else:
        node[last] = value
    return data


DELETE = object()

CASES: list[tuple[str, Any, str]] = [
    ("panels/1/count", 0, "panels[f].count: Input should be greater than or equal to 1"),
    ("panels/0/id", "Main", "panels[Main].id: String should match pattern"),
    ("panels/0/name", DELETE, "panels[main]: name is required"),
    ("panels/1/template", "nope", "panels[f].template: unknown template 'nope'"),
    ("panels/1/ids", ["x"], "panels[f]: a template instance needs count or ids"),
    ("panels/1/parent", "ghost", "panels[f-1].parent: unknown panel 'ghost'"),
    ("panels/1/parent", None, "panels: exactly one root panel"),
    ("project/power_factor", 1.5, "project.power_factor: Input should be less than or equal to 1"),
    ("project/colour", "red", "project.colour: Extra inputs are not permitted"),
    ("supply/phases", 2, "supply.phases: Input should be one of: 1, 3"),
    ("supply/system", "TN", "supply.system: Input should be"),
    ("panel_templates/flat/circuits/0/kind", "heater", "panel_templates.flat.circuits[l1].kind: Input should be"),
    ("panel_templates/flat/circuits/0/power_w", DELETE, "circuits[l1]: power_w or count x unit_power_w is required"),
    ("panel_templates/flat/circuits/0/count", 3, "circuits[l1]: give power_w or count x unit_power_w, not both"),
    ("panel_templates/flat/declared_power_w", 100, "panel_templates.flat: give declared_power_w or circuits, not both"),
    ("panel_templates/flat/feeder/length_m", -1, "feeder.length_m: Input should be greater than 0"),
    ("panels/1/declared_power_w", 10, "panels[f]: a template instance takes its load from the template"),
    ("panels/0/count", 2, "panels[main]: count and ids need a template"),
]


@pytest.mark.parametrize(("path", "value", "expected"), CASES)
def test_validation_errors(path: str, value: Any, expected: str) -> None:
    lines = errors(mutate(path, value))
    assert any(expected in line for line in lines), lines


def test_count_and_unit_power_together() -> None:
    data = base()
    data["panel_templates"]["flat"]["circuits"] = [{"id": "s", "kind": "socket", "count": 3}]
    assert any("count and unit_power_w go together" in line for line in errors(data))


def test_spare_needs_no_power() -> None:
    data = base()
    data["panel_templates"]["flat"]["circuits"].append({"id": "sp", "kind": "spare"})
    assert len(parse_spec(data).circuits) == 4


def test_duplicate_ids() -> None:
    data = base()
    data["panels"].append({"id": "f-1", "name": "X", "parent": "main"})
    assert any("duplicate id 'f-1'" in line for line in errors(data))


def test_duplicate_circuit_ids() -> None:
    data = base()
    data["panel_templates"]["flat"]["circuits"].append({"id": "l1", "kind": "spare"})
    assert any("duplicate id 'f-1-l1'" in line for line in errors(data))


def test_cycle() -> None:
    data = base()
    data["panels"].append({"id": "a", "name": "A", "parent": "b"})
    data["panels"].append({"id": "b", "name": "B", "parent": "a"})
    assert any("cycle" in line for line in errors(data))


@pytest.mark.parametrize("section", ["lightning"])
def test_reserved_sections(section: str) -> None:
    data = base()
    data[section] = {}
    assert errors(data) == [f"{section}: section not supported yet"]


def test_unknown_top_level_key() -> None:
    data = base()
    data["extra"] = 1
    assert errors(data) == ["extra: Extra inputs are not permitted"]


def test_load_errors(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("a: [", encoding="utf-8")
    with pytest.raises(SpecError, match="invalid YAML"):
        load_spec(bad)
    with pytest.raises(SpecError, match="cannot read"):
        load_spec(tmp_path / "missing.yaml")
    bad.write_text("- 1\n- 2\n", encoding="utf-8")
    with pytest.raises(SpecError, match="top level must be a mapping"):
        load_spec(bad)


def test_doc_example_validates() -> None:
    text = (EXAMPLE.parent.parent / "docs" / "spec.md").read_text(encoding="utf-8")
    block = text.split("```yaml\n", 1)[1].split("```", 1)[0]
    spec = parse_spec(yaml.safe_load(block))
    assert [p.id for p in spec.panels] == ["main", "flat-1", "flat-2", "lift"]


def _site(data: dict[str, Any]) -> dict[str, Any]:
    data["site"] = {"soil_resistivity": {"value": 100, "source": "assumed for test"}}
    data["earthing"] = {
        "electrodes": [
            {"id": "e1", "type": "rod", "length_m": 1.5, "diameter_mm": 20},
            {"id": "e2", "type": "plate", "length_m": 1.0, "width_m": 0.5, "depth_m": 1},
        ]
    }
    data["compensation"] = {"panel": "main", "target_power_factor": 0.95, "source": "test"}
    return data


def test_site_earthing_compensation_parse() -> None:
    spec = parse_spec(_site(base()))
    assert spec.site.soil_resistivity is not None and spec.site.soil_resistivity.verified is False
    assert [e.id for e in spec.earthing.electrodes] == ["e1", "e2"]
    assert spec.compensation is not None and spec.compensation.existing_kvar == 0


def test_site_errors() -> None:
    data = _site(base())
    data["earthing"]["electrodes"][1].pop("width_m")
    data["earthing"]["electrodes"][0]["width_m"] = 1
    assert errors(data) == [
        "earthing.electrodes[e1]: width_m is for plate electrodes only",
        "earthing.electrodes[e2]: a plate electrode needs width_m",
    ]
    data = _site(base())
    data["earthing"]["electrodes"][1]["id"] = "main"
    data["compensation"]["panel"] = "nope"
    assert errors(data) == [
        "earthing.electrodes[main].id: duplicate id 'main' (also panels)",
        "compensation.panel: no panel with id 'nope'",
    ]
    data = _site(base())
    data["compensation"]["target_power_factor"] = 1.2
    assert len(errors(data)) == 1


def _room(**over: object) -> dict[str, object]:
    room: dict[str, object] = {
        "id": "r1",
        "name": "Office",
        "length_m": 6,
        "width_m": 4,
        "height_m": 2.8,
        "work_plane_m": 0.75,
        "required_lux": {"value": 500, "source": "test"},
        "maintenance_factor": {"value": 0.8, "source": "test"},
        "reflectances": {"ceiling": 0.7, "wall": 0.5, "floor": 0.2},
        "luminaire": "led-panel-demo",
    }
    room.update(over)
    return room


def test_rooms_parse_and_validate() -> None:
    base = yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))
    spec = parse_spec(base)
    assert [r.id for r in spec.rooms] == ["r-office", "r-corridor"]
    for bad, key in (
        (_room(work_plane_m=3), "work_plane_m"),
        (_room(maintenance_factor={"value": 1.2, "source": "x"}), "maintenance_factor"),
        (_room(luminaire="nope"), "nope"),
        (_room(id="main"), "duplicate"),
        (_room(panel="nope"), "nope"),
    ):
        data = copy.deepcopy(base)
        data["rooms"] = [bad]
        with pytest.raises(SpecError) as err:
            parse_spec(data)
        assert key in "\n".join(err.value.lines)
