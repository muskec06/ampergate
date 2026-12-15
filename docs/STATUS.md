# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-1/07-phase1-gate](steps/phase-1/07-phase1-gate.md)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-15 phase 1 interim](reports/2026-12-15-phase-1-interim.md)
**Finished phases:** 0 (history: [phase-0](history/phase-0.md))

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 6 | done |
| 1 | Riser diagram | 7 | active |
| 2 | Rule profile TR | 6 | pending |
| 3 | Compensation and earthing | 6 | pending |
| 4 | Lighting and lightning protection | 6 | pending |
| 5 | Modular panel | 6 | pending |
| 6 | Agent interface | 5 | pending |
| 7 | Import and audit | 5 | pending |
| 8 | Main panel | 5 | pending |

## Phase 1 — Riser diagram

| Step | State | Commit |
| --- | --- | --- |
| [01-data-packs](steps/phase-1/01-data-packs.md) | done | 24f083c |
| [02-cable-breaker-selection](steps/phase-1/02-cable-breaker-selection.md) | done | 8b0e271 |
| [03-voltage-drop](steps/phase-1/03-voltage-drop.md) | done | 1e43e9c |
| [04-riser-layout](steps/phase-1/04-riser-layout.md) | done | 2b236b0 |
| [05-dxf-renderer](steps/phase-1/05-dxf-renderer.md) | done | f8c57ad |
| [06-tables](steps/phase-1/06-tables.md) | done | (see note) |
| [07-phase1-gate](steps/phase-1/07-phase1-gate.md) | pending | |

## Open items

- Owner to confirm (phase 0 modelling choices): demand = factor x subtree installed power (D-024); phase imbalance = max deviation from mean / mean (D-025); phase voltage = U/sqrt(3) (D-025). Needed before phase 2 limits.
- Owner to confirm: voltage-drop formula source (cited now as IEC 60364-5-52:2009 Annex G, unverified, D-035).
- Owner to supply for phase 1: voltage-drop formula source document and limit values with their source (step 03); riser-diagram drawing conventions (sheet size, what each feeder label shows) or a sample approved riser drawing (step 04); preferred DXF layer names (step 05).
- Owner to supply: one approved real project (riser diagram, load schedule, voltage-drop table) as a reference case; needed by phase 1 gate.
- Owner to supply: sample cable ampacity values with their source (catalogue or document name); needed by phase 1 step 01.
- Owner to decide: lightning-protection method and lighting input data source; needed by phase 4.
- Owner to name: who confirms regulation limits (`verified` flag) and which distribution company's templates come first; needed by phase 2.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- Comparing DXF only within one process: hid ezdxf set-order nondeterminism (D-039); compare across processes.

## Handoff notes (last 3)

### 06-tables — done (see git log)
- What exists: ampergate/layout/tables.py (`build_tables`, `layout_tables`, `format_cell`), layout/tables.yaml (columns, page grid), render/xlsx.py (`render_xlsx`), CLI `tables --lang --out` (AGD/SVG/DXF per page + XLSX), goldens load-schedule-1/voltage-drop-1 AGD + xlsx sha256; DXF class-order fix
- Next step will use: commands validate, calc, check, riser, tables; scripts/gate_phase0.py as the pattern for gate_phase1.py
- Run: uv run ampergate tables examples/apartment-block.yaml --lang tr --out out/
- Decision: D-038, D-039
- Preview (tr, voltage-drop page 2): title with page 2/2, 9 columns with Turkish headers, 36 rows, four notes (draft, illustrative pack, formula unverified, limits unverified)

### 05-dxf-renderer — done (f8c57ad)
- What exists: ampergate/render/dxf.py (`render_dxf(drawing, lang, style, spec_json)`, `read_payload(doc)`), style.yaml `dxf.layers`, `render --format dxf`, `riser` also writes riser.{en,tr}.dxf, rules `canonical_json(spec)`, golden hashes tests/golden/*.dxf.sha256
- Next step will use: `render_svg`/`render_dxf` for AGD tables (Table item), canonical_json for payload; openpyxl to add
- Run: uv run ampergate riser examples/apartment-block.yaml --out out/
- Decision: D-037
- Open/problem: DXF text font is a name only (DejaVuSans.ttf); owner's CAD may substitute; owner to name preferred layer names/font

### 04-riser-layout — done (2b236b0)
- What exists: ampergate/layout/riser.py (`layout_riser(spec, calc) -> Drawing`, tidy subtree intervals), layout/riser.yaml (grid), CLI `riser --out` (AGD + en/tr SVG), goldens tests/golden/apartment-block.riser.*
- Next step will use: Drawing from `layout_riser`, roles -> layers, symbols -> blocks, Text box_w for width factor
- Run: uv run ampergate riser examples/apartment-block.yaml --out out/ && bash scripts/preview.sh out/riser.tr.svg
- Decision: D-036
- Preview (tr): 686 x 243 mm sheet; supply label over main panel; bus with 11 feeders (10 flats + common), each with breaker, meter, 3-4 labels; lift under common; title block bottom right. Meter later moved below labels (riser.yaml) after the preview showed label/meter contact.
