# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-15/05-panels-and-types](steps/phase-15/05-panels-and-types.md)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-25 phase 15 interim](reports/2026-12-25-phase15-interim.md)
**Finished phases:** 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14 (history: [phase-0](history/phase-0.md), [phase-1](history/phase-1.md), [phase-2](history/phase-2.md), [phase-3](history/phase-3.md), [phase-4](history/phase-4.md), [phase-5](history/phase-5.md), [phase-6](history/phase-6.md), [phase-7](history/phase-7.md), [phase-8](history/phase-8.md), [phase-9](history/phase-9.md), [phase-10](history/phase-10.md), [phase-11](history/phase-11.md), [phase-12](history/phase-12.md), [phase-13](history/phase-13.md), [phase-14](history/phase-14.md))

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
| 13 | Plumbing risers | 4 | done |
| 14 | Project document set | 4 | done |
| 15 | Drawing quality | 7 | in progress |

## Phase 15 — drawing quality

| Step | State | Commit |
| --- | --- | --- |
| [01-levels-and-roles](steps/phase-15/01-levels-and-roles.md) | done | 6e34385 |
| [02-riser-by-storeys](steps/phase-15/02-riser-by-storeys.md) | done | 6e34385 |
| [03-title-block-cover](steps/phase-15/03-title-block-cover.md) | done | 29392b1 |
| [04a-tree-risers](steps/phase-15/04a-tree-risers.md) | done | 4928e6b |
| [04b-single-line](steps/phase-15/04b-single-line.md) | done | (see note) |
| [05-panels-and-types](steps/phase-15/05-panels-and-types.md) | pending |  |
| [06-phase15-gate](steps/phase-15/06-phase15-gate.md) | pending |  |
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
- Owner to supply (phase 13): a plumbing data pack with a recorded source and a license that allows it (fixture units and pipe steps per TS EN 806-3 / EN 12056-2 or the method in use); hot-water and simultaneity treatment if wanted (D-087, D-089).
- Owner to confirm (phase 14): set order and contents, sheet numbering format (prefix E-NN) against the distribution company, whether the cover needs more fields (D-092).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- Comparing DXF only within one process: hid ezdxf set-order nondeterminism (D-039); compare across processes.

## Handoff notes (last 3)

### 04b-single-line — done (see note)
- What exists: layout/single_line.py (`plan`, `centres`, `bus`, `under`), single_line.yaml, new substation_sld, generator_sld, compensation, earthing layouts; symbols transformer, generator, network, ats, mv-*, earth-*; tests/test_single_line.py
- Next step will use: `Canvas`, `finish`, `plan` for panel fronts; `block_height(spec, tpl)` in tables
- Run: uv run ampergate substation-diagram examples/substation-office.yaml --out out/
- Decision: D-103
- Open: the lightning roof plan, panel fronts and tables still have the old look (step 05)

### 04a-tree-risers — done (4928e6b)
- What exists: layout/parts.py (`Canvas`, `Label`, `key_label`, `literal_label`, `storey_bands`, `finish`), layout/tree_riser.py (`tree_sheet(spec, head, entries, notes, name)`), wc-*/pl-* symbols, tests/drawing_checks.py
- Next step will use: `Canvas`, `finish`, `legend(names, notes, ...)`, `check_overlaps`, `check_wires`, `check_inside`
- Run: uv run ampergate weak-current examples/apartment-block.yaml --out out/
- Decision: D-102
- Open: plumbing spaces carry panel names (the model hangs fixtures on panels)

### 03-title-block-cover — done (29392b1)
- What exists: layout/template.py (`title_block`, `block_height(spec, tpl, all_revisions)`, `sheet_number_box`), title block sizes in templates/*.yaml, spec `Revision`/`Document.revisions`, layout/sheetset.py `_cover` (register columns, project and installation data)
- Next step will use: `block_height(spec, tpl)`, `legend`, storey bands of layout/riser.py
- Run: uv run ampergate project-set examples/apartment-block.yaml --out out/set
- Decision: D-101
- Open: owner's BEDAŞ title block sample; table pages still leave A2 half empty (moved into step 05)
