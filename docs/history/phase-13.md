# Phase 13 — Plumbing risers (history)

### 01-plumbing-model — done (4121c65)
- What exists: spec `PlumbingRiser`/`PlumbingRiserX` (SpecFile.plumbing.risers, Spec.plumbing; expand `_plumbing`, `_ancestors`); data `FixtureType`, `PipeStep`, `PlumbingTables` (pack.plumbing from plumbing.yaml); check_pack fixture keys; example risers cw (11 spaces) and dr (10)
- Next step will use: `spec.plumbing[i].fixtures`, `pack.plumbing.fixture_types[k].supply_units/drainage_units`, `pack.plumbing.pipe_steps["supply"|"drainage"]`
- Run: uv run pytest -q tests/test_plumbing.py
- Decision: D-087 (phase 13), D-088

## Phase 13 — Plumbing risers

Chosen by the owner (D-087). Last listed later candidate.

| Step | State | Commit |
| --- | --- | --- |
| [01-plumbing-model](steps/phase-13/01-plumbing-model.md) | done | 4121c65 |
| [02-plumbing-sizing](steps/phase-13/02-plumbing-sizing.md) | done | b3eaf5c |
| [03-plumbing-riser](steps/phase-13/03-plumbing-riser.md) | done | 56771ba |
| [04-phase13-gate](steps/phase-13/04-phase13-gate.md) | done | 0608a20 |
| deferred: [phase-2/05-first-audit](steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

### 02-plumbing-sizing — done (b3eaf5c)
- What exists: ampergate/calc/plumbing.py (`plumbing(spec, pack)` -> list[PlRiserResult] with PlSegment panel/depth/fixtures/own_units/units/dn, depth-first from the head); CalcResult.plumbing; rule AG-PL-001; table `plumbing` (sheet "Plumbing"); seed pl-no-pipe-step
- Next step will use: `calc.plumbing[i].segments` (already in tree order with depth)
- Run: uv run pytest -q tests/test_plumbing.py
- Decision: D-089; hand case cw main 81 units DN 40, flat 8 DN 20; dr main 60 DN 100

### 03-plumbing-riser — done (56771ba)
- What exists: ampergate/layout/tree_riser.py (`tree_sheet(spec, rows, caption, name)`, `TreeRow`) + tree_riser.yaml (was weak_riser.yaml); layout/plumbing_riser.py (`layout_plumbing_riser(spec, calc, riser_id)`); CLI `plumbing`; goldens pl-cw.agd.json / pl-dr.tr.svg
- Next step will use: `layout_plumbing_riser`, `calc.plumbing`, seed pl-no-pipe-step
- Run: uv run ampergate plumbing examples/apartment-block.yaml --out out/
- Decision: D-090

### 04-phase13-gate — done (0608a20)
- What exists: scripts/gate_phase13.py (10 items, ~7 s, CI) -> evals/phase13_gate.json; STATUS "After phase 13"; phase-13 phase-end report
- Next step will use: owner's new phase or real data for the open items
- Run: uv run python scripts/gate_phase13.py --no-ci-check
- Open: plumbing pack is illustrative only (D-087)
