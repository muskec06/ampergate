# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-10/04-generator-diagram](steps/phase-10/04-generator-diagram.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-25 phase 9 phase-end](reports/2026-12-25-phase-9-phase-end.md)
**Finished phases:** 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 (history: [phase-0](history/phase-0.md), [phase-1](history/phase-1.md), [phase-2](history/phase-2.md), [phase-3](history/phase-3.md), [phase-4](history/phase-4.md), [phase-5](history/phase-5.md), [phase-6](history/phase-6.md), [phase-7](history/phase-7.md), [phase-8](history/phase-8.md), [phase-9](history/phase-9.md))

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 6 | done |
| 1 | Riser diagram | 7 | done |
| 2 | Rule profile TR | 7 | done (05 deferred) |
| 3 | Compensation and earthing | 6 | done |
| 4 | Lighting and lightning protection | 6 | done |
| 5 | Modular panel | 6 | done |
| 6 | Agent interface | 5 | done |
| 7 | Import and audit | 5 | done |
| 8 | Main panel | 5 | done |
| 9 | Short-circuit and selectivity | 5 | done |
| 10 | Generator sizing | 5 | active |

## Phase 10 — Generator sizing

Chosen by the agent on the owner's delegation (D-074). Remaining later candidates: weak-current
and plumbing riser diagrams, MV/transformer single-line diagram.

| Step | State | Commit |
| --- | --- | --- |
| [01-generator-model](steps/phase-10/01-generator-model.md) | done | dff4b9b |
| [02-generator-sizing](steps/phase-10/02-generator-sizing.md) | done | b5e2905 |
| [03-motor-starting](steps/phase-10/03-motor-starting.md) | done | (see note) |
| [04-generator-diagram](steps/phase-10/04-generator-diagram.md) | pending | |
| [05-phase10-gate](steps/phase-10/05-phase10-gate.md) | pending | |
| deferred: [phase-2/05-first-audit](steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

## Open items

- Owner to confirm (end of project, D-043): the 8 questions in docs/research/limits-tr-eu.md ("To confirm by the owner"), against the official regulation text and the TS HD 60364 parts listed there.
- Owner to confirm (phase 0 modelling choices): demand = factor x subtree installed power (D-024); phase imbalance = max deviation from mean / mean (D-025); phase voltage = U/sqrt(3) (D-025). Needed before phase 2 limits.
- Owner to confirm: voltage-drop formula source (cited now as IEC 60364-5-52:2009 Annex G, unverified, D-035).
- Owner to supply for phase 1: voltage-drop formula source document and limit values with their source (step 03); riser-diagram drawing conventions (sheet size, what each feeder label shows) or a sample approved riser drawing (step 04); preferred DXF layer names (step 05).
- Owner to supply: one approved real project (riser diagram, load schedule, voltage-drop table); phase 1 gate ran synthetic only; needed by phase 2 step 05 (first audit).
- Owner to supply: sample cable ampacity values with their source (catalogue or document name); needed by phase 1 step 01.
- Owner to decide (phase 3 steps 02, 04 stop and ask): target power factor source (EPDK reactive-energy rules) and earthing formula/limit source (Topraklamalar Yönetmeliği), or the agent gathers them flagged unverified (D-043); soil resistivity source (measurement report or assumed value).
- Owner to decide: lightning-protection method and lighting input data source; needed by phase 4.
- Owner to confirm: regulation limits and demand rules (D-043, docs/research/limits-tr-eu.md) and the BEDAŞ title block (docs/research/template-bedas.md, 4 questions; a sample approved sheet settles it).

- Owner to confirm (phases 4-8): lumen-method reference (D-050); lightning option A (D-052); spare-ratio source and catalogue data for modules/enclosures (D-053, D-054); stated voltage drop own vs cumulative (D-064); first vendors and catalogue licence (D-065, docs/research/vendor-catalogues.md); heat-loss method and enclosure dissipation reference (D-067); DWG support and converter licence; a few real riser DXF files for import tuning.
- Owner to supply/confirm (phase 9): supply fault level from the distribution company connection letter (or transformer data); short-circuit method and assumptions (D-070..D-072: c factors, infinite MV network, theta_e 160 degC, PE = phase conductor); a selectivity-ratio source if one is wanted for tr-interior (D-073); vendor breaking capacities, trip multiples and selectivity tables (private packs).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- Comparing DXF only within one process: hid ezdxf set-order nondeterminism (D-039); compare across processes.

## Handoff notes (last 3)

### 03-motor-starting — done (see git log)
- What exists: generator.py motor-start fields (`motor`, `motor_running_kva`, `start_load_kva`, `set_motor_start_kva`, `set_dip_pct`, `multiple`); rule AG-GEN-002 (+ skip reason no-motor-start-data, fix hints); motor-start row in the generator table; seed gen-motor-start
- Next step will use: `calc.generator` (id, chosen, rated_kva, required_kva, loads), `spec.generator.panels/circuits`, `calc.short_circuit` not needed
- Run: uv run pytest -q tests/test_generator.py
- Decision: D-077

### 02-generator-sizing — done (b5e2905)
- What exists: ampergate/calc/generator.py (`generator` -> `GeneratorResult`, `BackedLoad`); CalcResult.generator; rule AG-GEN-001 (+ fix hints, `generator` section kind); table generator (XLSX sheet, report, sources list derating); seed gen-too-small; no-breaker seed lists the new side effect
- Next step will use: `GeneratorResult.loads`, `spec.generator.motor_start_multiple`, motor circuits (kind motor) inside backed panels, `GeneratorSet.motor_start_kva/dip_pct`
- Run: uv run pytest -q tests/test_generator.py
- Decision: D-076

### 01-generator-model — done (dff4b9b)
- What exists: spec `Generator` (spec.generator; checks in expand `_check_site`), data `GeneratorSet`/`GeneratorTables`, `DataPack.generator_sets`, data/illustrative/generators.yaml (20/33/66/110 kVA); example backs panel common; tests/test_generator.py
- Next step will use: `spec.generator`, `calc.panels[pid].demand_w/power_factor`, `calc.circuits[cid]`, `pack.generator_sets`
- Run: uv run pytest -q tests/test_generator.py
- Decision: D-074 (phase 10 chosen), D-075
