# Phase 10 — Generator sizing (history)

### 01-generator-model — done (dff4b9b)
- What exists: spec `Generator` (spec.generator; checks in expand `_check_site`), data `GeneratorSet`/`GeneratorTables`, `DataPack.generator_sets`, data/illustrative/generators.yaml (20/33/66/110 kVA); example backs panel common; tests/test_generator.py
- Next step will use: `spec.generator`, `calc.panels[pid].demand_w/power_factor`, `calc.circuits[cid]`, `pack.generator_sets`
- Run: uv run pytest -q tests/test_generator.py
- Decision: D-074 (phase 10 chosen), D-075

### 02-generator-sizing — done (b5e2905)
- What exists: ampergate/calc/generator.py (`generator` -> `GeneratorResult`, `BackedLoad`); CalcResult.generator; rule AG-GEN-001 (+ fix hints, `generator` section kind); table generator (XLSX sheet, report, sources list derating); seed gen-too-small; no-breaker seed lists the new side effect
- Next step will use: `GeneratorResult.loads`, `spec.generator.motor_start_multiple`, motor circuits (kind motor) inside backed panels, `GeneratorSet.motor_start_kva/dip_pct`
- Run: uv run pytest -q tests/test_generator.py
- Decision: D-076

## Phase 10 — Generator sizing

Chosen by the agent on the owner's delegation (D-074). Remaining later candidates: weak-current
and plumbing riser diagrams, MV/transformer single-line diagram.

| Step | State | Commit |
| --- | --- | --- |
| [01-generator-model](steps/phase-10/01-generator-model.md) | done | dff4b9b |
| [02-generator-sizing](steps/phase-10/02-generator-sizing.md) | done | b5e2905 |
| [03-motor-starting](steps/phase-10/03-motor-starting.md) | done | 2fa0254 |
| [04-generator-diagram](steps/phase-10/04-generator-diagram.md) | done | bc083e2 |
| [05-phase10-gate](steps/phase-10/05-phase10-gate.md) | done | 94497d0 |
| deferred: [phase-2/05-first-audit](steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

### 03-motor-starting — done (2fa0254)
- What exists: generator.py motor-start fields (`motor`, `motor_running_kva`, `start_load_kva`, `set_motor_start_kva`, `set_dip_pct`, `multiple`); rule AG-GEN-002 (+ skip reason no-motor-start-data, fix hints); motor-start row in the generator table; seed gen-motor-start
- Next step will use: `calc.generator` (id, chosen, rated_kva, required_kva, loads), `spec.generator.panels/circuits`, `calc.short_circuit` not needed
- Run: uv run pytest -q tests/test_generator.py
- Decision: D-077

### 04-generator-diagram — done (bc083e2)
- What exists: ampergate/layout/generator_sld.py (`layout_generator_sld`, `grid`) + generator_sld.yaml; CLI `generator-diagram`; goldens generator-sld.agd.json/.tr.svg; describe knows the generator id
- Next step will use: `calc.generator`, `layout_generator_sld`, seeds gen-too-small / gen-motor-start
- Run: uv run ampergate generator-diagram examples/apartment-block.yaml --out out/
- Decision: D-078

### 05-phase10-gate — done (94497d0)
- What exists: scripts/gate_phase10.py (9 items, ~6 s, CI) -> evals/phase10_gate.json; STATUS "After phase 10"; phase-10 phase-end report
- Next step will use: owner's choice of a later candidate, or real data for the open items
- Run: uv run python scripts/gate_phase10.py --no-ci-check
- Open: generator data and inputs are illustrative (D-075..D-077)
