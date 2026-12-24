# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-4/01-rooms-luminaires](steps/phase-4/01-rooms-luminaires.md) — required-illuminance source: gathered and flagged under D-043 unless the owner supplies one
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-24 phase 3 phase-end](reports/2026-12-24-phase-3-phase-end.md)
**Finished phases:** 0, 1, 2, 3 (history: [phase-0](history/phase-0.md), [phase-1](history/phase-1.md), [phase-2](history/phase-2.md), [phase-3](history/phase-3.md))

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 6 | done |
| 1 | Riser diagram | 7 | done |
| 2 | Rule profile TR | 7 | done (05 deferred) |
| 3 | Compensation and earthing | 6 | done |
| 4 | Lighting and lightning protection | 6 | active |
| 5 | Modular panel | 6 | pending |
| 6 | Agent interface | 5 | pending |
| 7 | Import and audit | 5 | pending |
| 8 | Main panel | 5 | pending |

## Phase 4 — Lighting and lightning protection

| Step | State | Commit |
| --- | --- | --- |
| [01-rooms-luminaires](steps/phase-4/01-rooms-luminaires.md) | pending | |
| [02-lumen-method](steps/phase-4/02-lumen-method.md) | pending | |
| [03-lightning-method](steps/phase-4/03-lightning-method.md) | pending | |
| [04-lightning-drawing](steps/phase-4/04-lightning-drawing.md) | pending | |
| [05-calculation-report](steps/phase-4/05-calculation-report.md) | pending | |
| [06-phase4-gate](steps/phase-4/06-phase4-gate.md) | pending | |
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

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- Comparing DXF only within one process: hid ezdxf set-order nondeterminism (D-039); compare across processes.

## Handoff notes (last 3)

### 06-phase3-gate — done (see git log)
- What exists: scripts/gate_phase3.py (18 items, in CI) -> evals/phase3_gate.json PASS; 5 new seeds (17/17 detected), eval/reports/2026-12-24-seeded.md; docs/steps/phase-4/01..06; phase 3 phase-end report
- Next step will use: reserved spec section `rooms`, data pack pattern (luminaire_types), profile rule data, table builder
- Run: uv run python scripts/gate_phase3.py --no-ci-check
- Decision: phase 4 steps 01 and 03 stop and ask only for sources D-043 does not cover (copyrighted tables, lightning method choice)

### 05-earthing-drawing — done (967f52e)
- What exists: ampergate/layout/earthing.py (`layout_earthing`), layout/earthing.yaml, symbol `terminal`, CLI `earthing --out`, earthing table (AGD pages + XLSX sheet, notes: formula and soil source, bounds, limit), describe knows electrode ids; goldens tests/golden/apartment-block.earthing.*
- Next step will use: CLI `compensation`, `earthing`, `tables` outputs for the phase 3 gate
- Run: uv run ampergate earthing examples/apartment-block.yaml --out out/
- Decision: scheme is schematic (no conductor sizes: the spec has none yet)

### 04-earth-resistance — done, draft (6c5f84d)
- What exists: ampergate/calc/earthing.py (`earth_resistance`, `electrode_resistance`, EarthResult; ETTY Ek-K formulas in docstring, unverified), CalcResult.earthing, Electrode.area_m2 (foundation), check `earth_resistance_ohm`, findings AG-EARTH-001/002/003
- Next step will use: `calc.earthing.electrodes[id]` (formula, d_m, resistance_ohm), lower_bound_ohm, best_single_ohm, soil source
- Run: uv run pytest -q tests/test_earthing.py
- Decision: D-048; no TR earth-resistance limit found (AG-EARTH-001 skipped under tr-interior)
