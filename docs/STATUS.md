# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-13/04-phase13-gate](steps/phase-13/04-phase13-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-25 phase 12 phase-end](reports/2026-12-25-phase-12-phase-end.md)
**Finished phases:** 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12 (history: [phase-0](history/phase-0.md), [phase-1](history/phase-1.md), [phase-2](history/phase-2.md), [phase-3](history/phase-3.md), [phase-4](history/phase-4.md), [phase-5](history/phase-5.md), [phase-6](history/phase-6.md), [phase-7](history/phase-7.md), [phase-8](history/phase-8.md), [phase-9](history/phase-9.md), [phase-10](history/phase-10.md), [phase-11](history/phase-11.md), [phase-12](history/phase-12.md))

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
| 10 | Generator sizing | 5 | done |
| 11 | Weak-current risers | 4 | done |
| 12 | MV/LV substation single-line | 4 | done |
| 13 | Plumbing risers | 4 | active |

## Phase 13 — Plumbing risers

Chosen by the owner (D-087). Last listed later candidate.

| Step | State | Commit |
| --- | --- | --- |
| [01-plumbing-model](steps/phase-13/01-plumbing-model.md) | done | 4121c65 |
| [02-plumbing-sizing](steps/phase-13/02-plumbing-sizing.md) | done | b3eaf5c |
| [03-plumbing-riser](steps/phase-13/03-plumbing-riser.md) | done | (see note) |
| [04-phase13-gate](steps/phase-13/04-phase13-gate.md) | pending | |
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
- Owner to supply/confirm (phase 10): generator set catalogue (rated kVA, power factor, motor-start kVA and dip), site derating source, motor start multiple; whether backed panels count with their demand factor (D-076).
- Owner to supply (phase 11): a cited source for weak-current minimums (outlets per flat, cable categories), if they should be checked; preferred cable labels and outlet allowance; whether a star topology fits the systems in use (D-081).
- Owner to supply (phase 12): a cited transformer loading limit (illustrative 80 % today), whether MV cells or MV protection should be checked and against which source; real transformer data for examples (D-083, D-085).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- Comparing DXF only within one process: hid ezdxf set-order nondeterminism (D-039); compare across processes.

## Handoff notes (last 3)

### 03-plumbing-riser — done (see git log)
- What exists: ampergate/layout/tree_riser.py (`tree_sheet(spec, rows, caption, name)`, `TreeRow`) + tree_riser.yaml (was weak_riser.yaml); layout/plumbing_riser.py (`layout_plumbing_riser(spec, calc, riser_id)`); CLI `plumbing`; goldens pl-cw.agd.json / pl-dr.tr.svg
- Next step will use: `layout_plumbing_riser`, `calc.plumbing`, seed pl-no-pipe-step
- Run: uv run ampergate plumbing examples/apartment-block.yaml --out out/
- Decision: D-090

### 02-plumbing-sizing — done (b3eaf5c)
- What exists: ampergate/calc/plumbing.py (`plumbing(spec, pack)` -> list[PlRiserResult] with PlSegment panel/depth/fixtures/own_units/units/dn, depth-first from the head); CalcResult.plumbing; rule AG-PL-001; table `plumbing` (sheet "Plumbing"); seed pl-no-pipe-step
- Next step will use: `calc.plumbing[i].segments` (already in tree order with depth)
- Run: uv run pytest -q tests/test_plumbing.py
- Decision: D-089; hand case cw main 81 units DN 40, flat 8 DN 20; dr main 60 DN 100

### 01-plumbing-model — done (4121c65)
- What exists: spec `PlumbingRiser`/`PlumbingRiserX` (SpecFile.plumbing.risers, Spec.plumbing; expand `_plumbing`, `_ancestors`); data `FixtureType`, `PipeStep`, `PlumbingTables` (pack.plumbing from plumbing.yaml); check_pack fixture keys; example risers cw (11 spaces) and dr (10)
- Next step will use: `spec.plumbing[i].fixtures`, `pack.plumbing.fixture_types[k].supply_units/drainage_units`, `pack.plumbing.pipe_steps["supply"|"drainage"]`
- Run: uv run pytest -q tests/test_plumbing.py
- Decision: D-087 (phase 13), D-088
