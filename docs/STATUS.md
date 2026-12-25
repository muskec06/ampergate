# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** none scheduled — owner names a new phase, or supplies data for the open items below
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-25 phase 14 phase-end](reports/2026-12-25-phase-14-phase-end.md)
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

## After phase 14

Phases 0-14 are done. No later candidate is listed (docs/PROJECT.md section 7). Next work: owner
data for the open items below (verified limits, licensed packs, real projects), or a new phase the
owner names (ideas raised: quantity take-off and cost estimate, PV systems, cable tray fill).

| Step | State | Commit |
| --- | --- | --- |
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

### review-fixes — done (see git log)
- What exists: embedded font in render/pdf.py (`missing_glyphs`), CLI `_clear_old_set`, rules `_without_pack`, tests/test_pack_gaps.py, seeds earth-single-above-limit and title-block-empty, docs/spec.md sections of phases 9-14
- Next step will use: owner data for the open items (first real project, cable catalogue)
- Run: uv run ampergate project-set examples/apartment-block.yaml --out out/set
- Decision: D-095 (replaces D-093), D-096, D-097
- Open: 6 rules have a unit test but no seeded fault (four need a gap in the pack)

### 04-phase14-gate — done (efb3256)
- What exists: scripts/gate_phase14.py (9 items, ~5 s, CI) -> evals/phase14_gate.json; STATUS "After phase 14"; phase-14 phase-end report
- Next step will use: owner's new phase or real data for the open items
- Run: uv run python scripts/gate_phase14.py --no-ci-check
- Open: numbering format and set contents unconfirmed (D-092)

### 03-set-pdf — done (06e53c1)
- What exists: CLI `project-set` writes set.<lang>.pdf with bookmarks and set.json {project, spec_hash, pdf[{file, sha256}], sheets[{number, key, size_mm, files[{file, sha256}]}]}; tests in tests/test_sheetset.py
- Next step will use: `build_set`, `render_pdf_pages`, set.json
- Run: uv run ampergate project-set examples/apartment-block.yaml --out out/set
- Decision: D-094; apartment set PDF 46 pages (~390 kB), office 17
