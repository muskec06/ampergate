# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-5/01-module-counting](steps/phase-5/01-module-counting.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-24 phase 4 phase-end](reports/2026-12-24-phase-4-phase-end.md)
**Finished phases:** 0, 1, 2, 3, 4 (history: [phase-0](history/phase-0.md), [phase-1](history/phase-1.md), [phase-2](history/phase-2.md), [phase-3](history/phase-3.md), [phase-4](history/phase-4.md))

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 6 | done |
| 1 | Riser diagram | 7 | done |
| 2 | Rule profile TR | 7 | done (05 deferred) |
| 3 | Compensation and earthing | 6 | done |
| 4 | Lighting and lightning protection | 6 | done |
| 5 | Modular panel | 6 | active |
| 6 | Agent interface | 5 | pending |
| 7 | Import and audit | 5 | pending |
| 8 | Main panel | 5 | pending |

## Phase 5 — Modular panel

| Step | State | Commit |
| --- | --- | --- |
| [01-module-counting](steps/phase-5/01-module-counting.md) | pending | |
| [02-enclosure-selection](steps/phase-5/02-enclosure-selection.md) | pending | |
| [03-row-layout](steps/phase-5/03-row-layout.md) | pending | |
| [04-panel-front-view](steps/phase-5/04-panel-front-view.md) | pending | |
| [05-bom-labels](steps/phase-5/05-bom-labels.md) | pending | |
| [06-phase5-gate](steps/phase-5/06-phase5-gate.md) | pending | |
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

### 06-phase4-gate — done (see git log)
- What exists: scripts/gate_phase4.py (20 items, in CI) -> evals/phase4_gate.json PASS; docs/steps/phase-5/01..06; phase 4 phase-end report
- Next step will use: panel/circuit device data in the spec (breakers, RCDs, poles), data pack pattern, table builder
- Run: uv run python scripts/gate_phase4.py --no-ci-check
- Decision: phase 5 module widths and enclosures start as illustrative pack data; real catalogue data needs the owner (licence)

### 04-lightning-drawing — done (3deb04a)
- What exists: ampergate/layout/lightning.py (`layout_lightning`, `perimeter_point`), layout/lightning.yaml (scale list, plan area), CLI `lightning --out`, describe knows ref "lightning"; goldens tests/golden/apartment-block.lightning.*
- Next step will use: CLI `lightning`, `report`, `tables` for the phase 4 gate
- Run: uv run ampergate lightning examples/apartment-block.yaml --out out/
- Decision: roof plan drawn to the first scale in the list that fits; down conductors evenly along the perimeter from the lower-left corner

### 03-lightning-method — done (a58d996)
- What exists: spec `Lightning`, `CitedCount` (spec/model.py), electrode refs checked in expand; ampergate/calc/lightning.py (`lightning`, `LightningResult`), CalcResult.lightning; AG-LPS-001/002 (rules/builtin.py `_lightning`); lightning table; report includes it (pending list now empty); seeds 21/21
- Next step will use: `calc.lightning` (designed_down, mesh_m, lines_along_length/width), `spec.lightning` (length_m, width_m, electrodes)
- Run: uv run ampergate tables examples/apartment-block.yaml --out out/
- Decision: D-052 (option A decided by the agent at the owner's request; values cited in spec, geometry only)
