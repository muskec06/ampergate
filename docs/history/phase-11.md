# Phase 11 — Weak-current risers (history)

### 01-weak-current-model — done (6e382ca)
- What exists: spec `WeakSystem`/`WeakCurrent` (SpecFile.weak_current), `WeakSystemX` (Spec.weak_current, outlets per panel id), expand `_weak_current`; example systems tv (flat 3, common 1, allowance 8 m) and data (flat 2); tests/test_weak_current.py
- Next step will use: `spec.weak_current[i].outlets/head/outlet_allowance_m`, `Panel.feeder.length_m`, `Panel.parent`
- Run: uv run pytest -q tests/test_weak_current.py
- Decision: D-079 (phase 11), D-080

## Phase 11 — Weak-current risers

Chosen by the owner (weak-current part of the candidate; plumbing risers stay a candidate, D-079).

| Step | State | Commit |
| --- | --- | --- |
| [01-weak-current-model](steps/phase-11/01-weak-current-model.md) | done | 6e382ca |
| [02-weak-current-quantities](steps/phase-11/02-weak-current-quantities.md) | done | 4015270 |
| [03-weak-current-riser](steps/phase-11/03-weak-current-riser.md) | done | 7d4fd51 |
| [04-phase11-gate](steps/phase-11/04-phase11-gate.md) | done | ea8e1d1 |
| deferred: [phase-2/05-first-audit](steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

### 02-weak-current-quantities — done (4015270)
- What exists: ampergate/calc/weakcurrent.py (`weak_current` -> list[`WcSystemResult`], `WcBox`); CalcResult.weak_current; rule AG-WC-001 (+ fix hint); table weak_current (XLSX sheet, report, allowance in sources); seed wc-no-feeder-length
- Next step will use: `calc.weak_current` (head, boxes with panel/outlets/riser_m, cable), `spec.panels` tree
- Run: uv run pytest -q tests/test_weak_current.py
- Decision: D-081

### 03-weak-current-riser — done (7d4fd51)
- What exists: ampergate/layout/weak_riser.py (`layout_weak_riser(spec, calc, system_id)`, `_rows`) + weak_riser.yaml; CLI `weak-current`; goldens wc-tv.agd.json / wc-data.tr.svg; i18n per kind (head label, title)
- Next step will use: `layout_weak_riser`, `calc.weak_current`, seed wc-no-feeder-length
- Run: uv run ampergate weak-current examples/apartment-block.yaml --out out/
- Decision: D-082

### 04-phase11-gate — done (ea8e1d1)
- What exists: scripts/gate_phase11.py (10 items, ~6 s, CI) -> evals/phase11_gate.json; STATUS "After phase 11"; phase-11 phase-end report
- Next step will use: owner's choice of a later candidate, or real data for the open items
- Run: uv run python scripts/gate_phase11.py --no-ci-check
- Open: no regulation minimums for weak current yet (D-079)
