# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from ampergate.evaluate.seeded import Expect, Patch, SeedResult, apply_patch, evaluate_all, report_md

ROOT = Path(__file__).parent.parent
SEEDED = ROOT / "eval" / "seeded"


@pytest.fixture(scope="module")
def evaluation() -> tuple[list[str], list[str], list[SeedResult]]:
    return evaluate_all(SEEDED, ROOT)


def test_baseline_reviewed(evaluation: tuple[list[str], list[str], list[SeedResult]]) -> None:
    listed, found, _ = evaluation
    assert listed == found


def test_every_seed_detected_without_false_positive(
    evaluation: tuple[list[str], list[str], list[SeedResult]],
) -> None:
    seeds = evaluation[2]
    assert len(seeds) >= 10
    assert [s.name for s in seeds if not s.detected] == []
    assert {s.name: s.false_positives for s in seeds if s.false_positives} == {}


def test_every_check_has_a_seed(evaluation: tuple[list[str], list[str], list[SeedResult]]) -> None:
    kinds = {s.expected.split(" ")[0] for s in evaluation[2]}
    checks = {"AG-SPEC-001", "AG-BAL-001", "AG-VD-001", *(f"AG-SEL-00{i}" for i in range(1, 6))}
    assert checks <= kinds


def test_report_deterministic(evaluation: tuple[list[str], list[str], list[SeedResult]]) -> None:
    text = report_md("2026-01-01", *evaluation)
    assert text == report_md("2026-01-01", *evaluate_all(SEEDED, ROOT))
    assert "false positives 0." in text


def test_apply_patch() -> None:
    data: dict[str, Any] = {"panels": [{"id": "a", "x": 1, "items": [{"id": "c"}]}]}
    apply_patch(data, Patch(op="set", path="panels/a/x", value=2))
    apply_patch(data, Patch(op="append", path="panels/a/items", value={"id": "d"}))
    apply_patch(data, Patch(op="remove", path="panels/a/items/c"))
    assert data == {"panels": [{"id": "a", "x": 2, "items": [{"id": "d"}]}]}
    with pytest.raises(KeyError):
        apply_patch(data, Patch(op="set", path="panels/zz/x", value=1))


def test_expect_needs_a_target() -> None:
    with pytest.raises(ValueError, match="expect"):
        Expect().result()
