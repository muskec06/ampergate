# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 15 gate: drawing quality of every sheet by numbers.

For both examples and both title block templates: nothing overlaps, no wire runs through a text or
symbol, everything lies inside the sheet, texts fit their boxes and table cells, no text is smaller
than MIN_TEXT, and the sheets are used. The limits are ampergate's own drawing rules (D-106), not
values of a standard. Writes evals/phase15_gate.json; exits 1 when an item fails. Items that need
the owner are recorded with pass null. Run: python3 scripts/gate_phase15.py [--no-ci-check].
"""

from __future__ import annotations

import json
import sys
import time
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ampergate.calc import calculate  # noqa: E402
from ampergate.drawing import describe  # noqa: E402
from ampergate.drawing.describe import item_box  # noqa: E402
from ampergate.drawing.model import Drawing, Table, Text  # noqa: E402
from ampergate.drawing.textwidth import text_width  # noqa: E402
from ampergate.layout.sheetset import SetSheet, build_set  # noqa: E402
from ampergate.render.style import default_style  # noqa: E402
from ampergate.render.svg import text_of  # noqa: E402
from ampergate.spec import load_spec  # noqa: E402
from scripts.gate_phase0 import ci_state, i18n_equal  # noqa: E402
from tests.drawing_checks import check_inside, check_overlaps, check_wires, crosses  # noqa: E402

EXAMPLES = ("apartment-block", "substation-office")
TEMPLATES = ("generic", "bedas")
MIN_TEXT = 2.0  # mm
MIN_FILL = 0.15  # share of the 10 mm squares of a sheet that carry something
MEAN_FILL = 0.35
CELL = 10.0
Item = dict[str, object]


def fill(d: Drawing) -> float:
    """Share of the sheet's 10 mm squares touched by an item; the sheet frame does not count."""
    used: set[tuple[int, int]] = set()
    for it in d.items:
        if it.role == "frame" and it.ref == "sheet":
            continue
        x0, y0, x1, y1 = item_box(it, d)
        used |= {
            (i, j)
            for i in range(int(x0 // CELL), int(x1 // CELL) + 1)
            for j in range(int(y0 // CELL), int(y1 // CELL) + 1)
        }
    return len(used) * CELL * CELL / (d.sheet.width * d.sheet.height)


def smallest_text(d: Drawing) -> float:
    return min(i.height if isinstance(i, Text) else i.text_height for i in d.items if isinstance(i, Text | Table))


def texts_fit(d: Drawing) -> None:
    assert "text over box: none" in describe(d)
    pad = 2 * default_style().text.cell_padding
    tables = [i for i in d.items if isinstance(i, Table)]
    for t in tables:
        for row in [[c.header for c in t.columns], *t.rows]:
            for c, cell in zip(t.columns, row, strict=True):
                for lang in ("en", "tr"):
                    value = text_of(cell, lang)
                    assert text_width(value, t.text_height) <= c.width - pad + 1e-9, value
    boxes = [item_box(i, d) for i in d.items if isinstance(i, Text)]
    for t in tables:
        assert not any(crosses(item_box(t, d), b) for b in boxes), "text on a table"


def failing(sheets: list[SetSheet], check: Callable[[Drawing], None]) -> list[str]:
    bad: list[str] = []
    for s in sheets:
        try:
            check(s.drawing)
        except AssertionError as e:
            bad.append(f"{s.key}: {str(e)[:120]}")
    return bad


def main() -> int:
    started = time.perf_counter()
    items: list[Item] = []
    checks: dict[str, Callable[[Drawing], None]] = {
        "no overlapping texts and symbols": check_overlaps,
        "no wire through a text or a symbol of another element": check_wires,
        "everything inside the sheet": check_inside,
        "texts fit their boxes and cells, none on a table": texts_fit,
    }
    for name in EXAMPLES:
        base = load_spec(ROOT / "examples" / f"{name}.yaml")
        for template in TEMPLATES:
            spec = base.model_copy(update={"project": base.project.model_copy(update={"template": template})})
            sheets = build_set(spec, calculate(spec))
            tag = f"{name}/{template} ({len(sheets)} sheets)"
            for label, check in checks.items():
                bad = failing(sheets, check)
                items.append({"item": f"{tag}: {label}", "pass": not bad, "detail": "; ".join(bad)})
            low = min(smallest_text(s.drawing) for s in sheets)
            items.append({"item": f"{tag}: smallest text {low:g} mm >= {MIN_TEXT:g}", "pass": low >= MIN_TEXT})
            fills = {s.key: fill(s.drawing) for s in sheets}
            worst = min(fills, key=lambda k: fills[k])
            mean = sum(fills.values()) / len(fills)
            items.append(
                {
                    "item": f"{tag}: sheet fill mean {mean:.2f} >= {MEAN_FILL}, least {fills[worst]:.2f} >= {MIN_FILL}",
                    "pass": mean >= MEAN_FILL and fills[worst] >= MIN_FILL,
                    "detail": f"least: {worst}",
                }
            )
    items.append(
        {
            "item": "look of the sheets compared with an approved project",
            "pass": None,
            "detail": "owner to supply an approved riser sheet",
        }
    )
    ok, detail = i18n_equal()
    items.append({"item": "i18n key sets and placeholders equal", "pass": ok, "detail": detail})
    ci, detail = ci_state("--no-ci-check" in sys.argv)
    items.append({"item": "CI green on main", "pass": ci, "detail": detail})
    seconds = round(time.perf_counter() - started, 1)
    passed = all(i["pass"] is not False for i in items)
    result = {"gate": "phase-15", "result": "PASS" if passed else "FAIL", "items": items, "run_time_s": seconds}
    (ROOT / "evals").mkdir(exist_ok=True)
    (ROOT / "evals" / "phase15_gate.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    failed = [f"{i['item']}: {i.get('detail', '')}" for i in items if i["pass"] is False]
    print(f"phase 15 gate: {result['result']} ({len(items)} items, {seconds} s)", *failed, sep="\n")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
