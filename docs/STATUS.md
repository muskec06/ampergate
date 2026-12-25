# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-11/04-phase11-gate](steps/phase-11/04-phase11-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-25 phase 10 phase-end](reports/2026-12-25-phase-10-phase-end.md)
**Finished phases:** 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10 (history: [phase-0](history/phase-0.md), [phase-1](history/phase-1.md), [phase-2](history/phase-2.md), [phase-3](history/phase-3.md), [phase-4](history/phase-4.md), [phase-5](history/phase-5.md), [phase-6](history/phase-6.md), [phase-7](history/phase-7.md), [phase-8](history/phase-8.md), [phase-9](history/phase-9.md), [phase-10](history/phase-10.md))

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
| 11 | Weak-current risers | 4 | active |

## Phase 11 — Weak-current risers

Chosen by the owner (weak-current part of the candidate; plumbing risers stay a candidate, D-079).

| Step | State | Commit |
| --- | --- | --- |
| [01-weak-current-model](steps/phase-11/01-weak-current-model.md) | done | 6e382ca |
| [02-weak-current-quantities](steps/phase-11/02-weak-current-quantities.md) | done | 4015270 |
| [03-weak-current-riser](steps/phase-11/03-weak-current-riser.md) | done | (see note) |
| [04-phase11-gate](steps/phase-11/04-phase11-gate.md) | pending | |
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

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- Comparing DXF only within one process: hid ezdxf set-order nondeterminism (D-039); compare across processes.

## Handoff notes (last 3)

### 03-weak-current-riser — done (see git log)
- What exists: ampergate/layout/weak_riser.py (`layout_weak_riser(spec, calc, system_id)`, `_rows`) + weak_riser.yaml; CLI `weak-current`; goldens wc-tv.agd.json / wc-data.tr.svg; i18n per kind (head label, title)
- Next step will use: `layout_weak_riser`, `calc.weak_current`, seed wc-no-feeder-length
- Run: uv run ampergate weak-current examples/apartment-block.yaml --out out/
- Decision: D-082

### 02-weak-current-quantities — done (4015270)
- What exists: ampergate/calc/weakcurrent.py (`weak_current` -> list[`WcSystemResult`], `WcBox`); CalcResult.weak_current; rule AG-WC-001 (+ fix hint); table weak_current (XLSX sheet, report, allowance in sources); seed wc-no-feeder-length
- Next step will use: `calc.weak_current` (head, boxes with panel/outlets/riser_m, cable), `spec.panels` tree
- Run: uv run pytest -q tests/test_weak_current.py
- Decision: D-081

### 01-weak-current-model — done (6e382ca)
- What exists: spec `WeakSystem`/`WeakCurrent` (SpecFile.weak_current), `WeakSystemX` (Spec.weak_current, outlets per panel id), expand `_weak_current`; example systems tv (flat 3, common 1, allowance 8 m) and data (flat 2); tests/test_weak_current.py
- Next step will use: `spec.weak_current[i].outlets/head/outlet_allowance_m`, `Panel.feeder.length_m`, `Panel.parent`
- Run: uv run pytest -q tests/test_weak_current.py
- Decision: D-079 (phase 11), D-080
