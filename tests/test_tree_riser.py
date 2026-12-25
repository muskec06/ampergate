# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Weak-current and plumbing risers by storeys (phase 15 step 04a, D-102)."""

from __future__ import annotations

from pathlib import Path

import pytest

from ampergate.calc import calculate
from ampergate.drawing.model import Drawing, Line, SymbolRef
from ampergate.layout.plumbing_riser import layout_plumbing_riser
from ampergate.layout.weak_riser import layout_weak_riser
from ampergate.spec import load_spec
from ampergate.spec.model import Spec, WeakSystemX
from tests.drawing_checks import check_inside, check_no_shared_lines, check_overlaps, check_wires
from tests.test_riser import hard_case

EXAMPLE = Path(__file__).parent.parent / "examples" / "apartment-block.yaml"


def hard_weak(head: str) -> tuple[Spec, Drawing]:
    """The riser test's hard case: spaces three deep on six storeys, or a head on a middle panel."""
    spec = hard_case()
    parent = {p.id: p.parent for p in spec.panels}

    def below(pid: str | None) -> bool:
        return pid is not None and (parent[pid] == head or below(parent[pid]))

    outlets = {p.id: 2 for p in spec.panels if below(p.id) and p.id != "s2"}
    system = WeakSystemX(id="tv", kind="tv", head=head, outlets=outlets, name=None, cable=None, outlet_allowance_m=None)
    spec = spec.model_copy(update={"weak_current": [system]})
    d = layout_weak_riser(spec, calculate(spec), "tv")
    assert d is not None
    return spec, d


@pytest.mark.parametrize("head", ["main", "shop", "s2", "park"])
def test_hard_case_is_clean_and_in_its_storeys(head: str) -> None:
    spec, d = hard_weak(head)
    check_overlaps(d)
    check_wires(d)
    check_inside(d)
    check_no_shared_lines(d, {p.id: p.parent for p in spec.panels})
    assert spec.building is not None
    lines = sorted({i.y1 for i in d.items if isinstance(i, Line) and i.role == "grid"})
    order = [x.id for x in spec.building.levels]
    level = {p.id: p.level for p in spec.panels}
    symbols = {i.ref: i for i in d.items if isinstance(i, SymbolRef) and i.ref != "sheet"}
    for pid, s in symbols.items():
        k = order.index(level[pid] or "")
        assert lines[k] < s.y < lines[k + 1], pid
    if head in ("main", "shop"):  # a space without outlets on the way is a branch box
        assert symbols["s2"].name == "branch-box" and symbols["x1"].name == "wc-tv"


def test_examples_are_clean() -> None:
    spec = load_spec(EXAMPLE)
    calc = calculate(spec)
    drawings = [layout_weak_riser(spec, calc, w.id) for w in spec.weak_current]
    drawings += [layout_plumbing_riser(spec, calc, r.id) for r in calc.plumbing]
    assert len(drawings) == 4
    for d in drawings:
        assert d is not None
        check_overlaps(d)
        check_wires(d)
        check_inside(d)


def test_without_building() -> None:
    spec = load_spec(EXAMPLE).model_copy(update={"building": None})
    spec = spec.model_copy(update={"panels": [p.model_copy(update={"level": None}) for p in spec.panels]})
    d = layout_weak_riser(spec, calculate(spec), "tv")
    assert d is not None
    check_overlaps(d)
    check_wires(d)
    check_inside(d)
    assert not [i for i in d.items if i.role in ("zone", "grid")]
