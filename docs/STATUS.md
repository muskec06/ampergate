# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-14/04-phase14-gate](steps/phase-14/04-phase14-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-25 phase 13 phase-end](reports/2026-12-25-phase-13-phase-end.md)
**Finished phases:** 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13 (history: [phase-0](history/phase-0.md), [phase-1](history/phase-1.md), [phase-2](history/phase-2.md), [phase-3](history/phase-3.md), [phase-4](history/phase-4.md), [phase-5](history/phase-5.md), [phase-6](history/phase-6.md), [phase-7](history/phase-7.md), [phase-8](history/phase-8.md), [phase-9](history/phase-9.md), [phase-10](history/phase-10.md), [phase-11](history/phase-11.md), [phase-12](history/phase-12.md), [phase-13](history/phase-13.md))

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
| 14 | Project document set | 4 | active |

## Phase 14 — Project document set

Chosen by the owner (D-091).

| Step | State | Commit |
| --- | --- | --- |
| [01-sheet-set](steps/phase-14/01-sheet-set.md) | done | 9ae51e1 |
| [02-pdf-renderer](steps/phase-14/02-pdf-renderer.md) | done | 3cbf8a0 |
| [03-set-pdf](steps/phase-14/03-set-pdf.md) | done | (see note) |
| [04-phase14-gate](steps/phase-14/04-phase14-gate.md) | pending | |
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

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- Comparing DXF only within one process: hid ezdxf set-order nondeterminism (D-039); compare across processes.

## Handoff notes (last 3)

### 03-set-pdf — done (see git log)
- What exists: CLI `project-set` writes set.<lang>.pdf with bookmarks and set.json {project, spec_hash, pdf[{file, sha256}], sheets[{number, key, size_mm, files[{file, sha256}]}]}; tests in tests/test_sheetset.py
- Next step will use: `build_set`, `render_pdf_pages`, set.json
- Run: uv run ampergate project-set examples/apartment-block.yaml --out out/set
- Decision: D-094; apartment set PDF 46 pages (~390 kB), office 17

### 02-pdf-renderer — done (3cbf8a0)
- What exists: ampergate/render/pdf.py (`render_pdf(drawing, lang)`, `render_pdf_pages(pages, lang, outline)` multi-page with bookmarks already); CLI `render --format pdf`; tests/test_pdf.py (xref check, glyph encoding)
- Next step will use: `render_pdf_pages([s.drawing ...], lang, outline=[f"{s.number} {title}"])`, `build_set`
- Run: uv run ampergate render out/riser.agd.json --format pdf --lang tr
- Decision: D-093; checked visually with pdftoppm (dev only, not a dependency)

### 01-sheet-set — done (9ae51e1)
- What exists: ampergate/layout/sheetset.py (`collect_sheets`, `build_set` -> list[SetSheet key/number/drawing], `_cover`, `_numbered`) + sheetset.yaml; spec `document.drawing_prefix`; CLI `project-set` (files <number>-<key>.*, set.json); goldens set.json, E-01-cover.agd.json
- Next step will use: `Drawing` items as rendered by render/svg.py (same text box and squeeze rules), `render.style.default_style()`
- Run: uv run ampergate project-set examples/apartment-block.yaml --out out/set
- Decision: D-091 (phase 14), D-092; apartment 46 sheets, office 17
