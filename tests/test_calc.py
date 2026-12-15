# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Hand-calculated cases; the working is in each docstring."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from ampergate.calc import calculate, to_json
from ampergate.calc.load import NOTE_NO_DEMAND_FACTOR
from ampergate.cli import app
from ampergate.spec import parse_spec

ROOT = Path(__file__).parent.parent
EXAMPLE = ROOT / "examples" / "apartment-block.yaml"
GOLDEN = ROOT / "tests" / "golden" / "apartment-block.calc.json"


def spec(panels: list[dict[str, Any]], voltage: float = 400, phases: int = 3, pf: float = 1.0) -> Any:
    return parse_spec(
        {
            "project": {"name": "T", "profile": "none", "power_factor": pf},
            "supply": {"voltage_v": voltage, "phases": phases, "system": "TN-S"},
            "panels": panels,
        }
    )


def main(circuits: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    return {"id": "main", "name": "Main", "circuits": circuits, **extra}


def test_single_phase_current() -> None:
    """230 V single-phase supply. 2300 W, pf 1: I = 2300 / 230 = 10.00 A.
    1840 W, pf 0.8: I = 1840 / (230 * 0.8) = 10.00 A."""
    r = calculate(
        spec(
            [
                main(
                    [
                        {"id": "a", "kind": "fixed-load", "power_w": 2300},
                        {"id": "b", "kind": "fixed-load", "power_w": 1840, "power_factor": 0.8},
                    ]
                )
            ],
            voltage=230,
            phases=1,
        )
    )
    assert r.circuits["main-a"].current_a == pytest.approx(10.0)
    assert r.circuits["main-b"].current_a == pytest.approx(10.0)
    assert r.circuits["main-a"].phase == "L1"
    assert r.panels["main"].phase == "L1"


def test_three_phase_current() -> None:
    """400 V, L123, 10000 W, pf 1: I = 10000 / (sqrt(3) * 400) = 14.434 A.
    Phase voltage 400 / sqrt(3) = 230.94 V; a 2309.4 W single-phase load draws 10.00 A."""
    r = calculate(
        spec(
            [
                main(
                    [
                        {"id": "m", "kind": "motor", "power_w": 10000, "phase": "L123"},
                        {"id": "h", "kind": "fixed-load", "power_w": 2309.4, "phase": "L2"},
                    ]
                )
            ]
        )
    )
    assert r.circuits["main-m"].current_a == pytest.approx(14.434, abs=1e-3)
    assert r.circuits["main-h"].current_a == pytest.approx(10.0, abs=1e-3)
    p = r.panels["main"]
    assert p.phase_w == pytest.approx({"L1": 3333.33, "L2": 5642.73, "L3": 3333.33}, abs=0.01)


def test_panel_power_factor() -> None:
    """1000 W pf 1 (Q 0) + 1000 W pf 0.8 (Q = 1000 * 0.75 = 750 var):
    pf = 2000 / sqrt(2000^2 + 750^2) = 2000 / 2136.0 = 0.9363."""
    r = calculate(
        spec(
            [
                main(
                    [
                        {"id": "a", "kind": "fixed-load", "power_w": 1000, "phase": "L1"},
                        {"id": "b", "kind": "fixed-load", "power_w": 1000, "phase": "L1", "power_factor": 0.8},
                    ]
                )
            ]
        )
    )
    assert r.panels["main"].power_factor == pytest.approx(0.9363, abs=1e-4)


def test_balancing_and_imbalance() -> None:
    """Loads 3000, 2000, 2000, 1000 W, no phases. Largest first to the lightest phase:
    3000 -> L1; 2000 -> L2; 2000 -> L3; 1000 -> L2 (L2 = L3 = 2000, tie -> L2).
    L1 3000, L2 3000, L3 2000; mean 2666.67; max deviation 666.67 -> 25.00 %."""
    r = calculate(
        spec(
            [
                main(
                    [
                        {"id": "d", "kind": "socket", "power_w": 1000},
                        {"id": "b", "kind": "socket", "power_w": 2000},
                        {"id": "a", "kind": "socket", "power_w": 3000},
                        {"id": "c", "kind": "socket", "power_w": 2000},
                        {"id": "s", "kind": "spare"},
                    ]
                )
            ]
        )
    )
    assert {k: c.phase for k, c in r.circuits.items()} == {
        "main-d": "L2",
        "main-b": "L2",
        "main-a": "L1",
        "main-c": "L3",
        "main-s": None,
    }
    assert r.circuits["main-a"].phase_source == "assigned"
    assert r.panels["main"].phase_w == {"L1": 3000, "L2": 3000, "L3": 2000}
    assert r.panels["main"].imbalance_pct == pytest.approx(25.0)


def test_spec_phase_kept() -> None:
    """A 3000 W load fixed on L1 stays there; the 1000 W load goes to the lightest phase L2."""
    r = calculate(
        spec(
            [
                main(
                    [
                        {"id": "a", "kind": "socket", "power_w": 3000, "phase": "L1"},
                        {"id": "b", "kind": "socket", "power_w": 1000},
                    ]
                )
            ]
        )
    )
    assert r.circuits["main-a"].phase_source == "spec"
    assert r.circuits["main-b"].phase == "L2"


def flats(factor: dict[str, Any] | None) -> list[dict[str, Any]]:
    root: dict[str, Any] = {"id": "main", "name": "Main"}
    if factor is not None:
        root["demand_factor"] = factor
    return [
        root,
        *(
            {
                "id": f"f{n}",
                "name": f"Flat {n}",
                "parent": "main",
                "feeder": {"length_m": 5, "meter": {"kind": "single-phase"}},
                "circuits": [{"id": "x", "kind": "fixed-load", "power_w": 4000}],
            }
            for n in (1, 2)
        ),
    ]


def test_demand_factor() -> None:
    """Two single-phase flats of 4000 W: f1 -> L1, f2 -> L2. Factor 0.5 on main:
    demand = 0.5 * 8000 = 4000 W; phase powers scaled by 4000 / 8000: L1 2000, L2 2000, L3 0.
    Three-phase current = 4000 / (sqrt(3) * 400) = 5.77 A."""
    r = calculate(spec(flats({"value": 0.5, "source": "test value", "verified": False})))
    m = r.panels["main"]
    assert (m.installed_w, m.demand_w) == (8000, 4000)
    assert m.phase_w == {"L1": 2000, "L2": 2000, "L3": 0}
    assert m.current_a == pytest.approx(5.774, abs=1e-3)
    assert m.notes == []
    assert m.demand_factor is not None and m.demand_factor.source == "test value"
    assert r.panels["f1"].phase == "L1" and r.panels["f2"].phase == "L2"
    assert r.circuits["f2-x"].phase == "L2"
    assert r.circuits["f2-x"].phase_source == "panel"


def test_no_demand_factor() -> None:
    """Without a factor demand equals installed and the note says so."""
    m = calculate(spec(flats(None))).panels["main"]
    assert m.demand_w == m.installed_w == 8000
    assert m.notes == [NOTE_NO_DEMAND_FACTOR]


def test_declared_power_balanced() -> None:
    """A three-phase panel declared at 9000 W puts 3000 W on each phase; imbalance 0 %."""
    r = calculate(
        spec(
            [{"id": "main", "name": "Main"}, {"id": "lift", "name": "Lift", "parent": "main", "declared_power_w": 9000}]
        )
    )
    assert r.panels["main"].phase_w == {"L1": 3000, "L2": 3000, "L3": 3000}
    assert r.panels["main"].imbalance_pct == 0


def test_golden_and_deterministic(tmp_path: Path) -> None:
    runner = CliRunner()
    outputs: list[bytes] = []
    for n in (1, 2):
        out = tmp_path / str(n)
        result = runner.invoke(app, ["calc", str(EXAMPLE), "--out", str(out)])
        assert result.exit_code == 0, result.output
        outputs.append((out / "calc.json").read_bytes())
    assert outputs[0] == outputs[1]
    assert outputs[0] == GOLDEN.read_bytes()


def test_to_json_rounding() -> None:
    r = calculate(spec([main([{"id": "a", "kind": "socket", "power_w": 1000.4, "phase": "L1"}])]))
    text = to_json(r)
    assert '"installed_w": 1000,' in text
    assert '"current_a": 4.33,' in text
