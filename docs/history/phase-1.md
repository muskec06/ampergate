# Phase 1 history

Older handoff notes.

### 01-data-packs — done (24f083c)
- What exists: ampergate/data (model.py DataPack/CableType/CableSize/BreakerSeries, load.py `load_pack`, `list_packs`, search path), data/illustrative (invented), spec `project.data_pack` + circuit `installation` with key checks, Report.data_pack shown in summary, CLI `data list|show`
- Next step will use: `load_pack(spec.project.data_pack)`, `pack.cable_types[k].sizes[i].ampacity_a[method]`, `pack.breaker_series[k].rated_a`; feeder/circuit `cable`/`breaker` text becomes pack keys
- Run: uv run ampergate data show illustrative --lang tr
- Decision: D-032 (search path, shipped packs), D-033 (illustrative values; owner sample not supplied)
- Open/problem: owner sample ampacities not supplied (open item stays)

### 02-cable-breaker-selection — done (8b0e271)
- What exists: ampergate/calc/select.py (`select`, Selection, SelectionResult; inequalities in docstring), CalcResult.selection, spec `project.defaults`, structured `cable`/`breaker`, `limits.cable_breaker_coordination` and `min_cross_section_mm2`, rules AG-SEL-001..005
- Next step will use: `calc.selection.items[id].cable` (type, mm2) -> `pack.cable_types[type].sizes` r/x ohm/km; feeder/circuit length_m; CalcResult currents
- Run: uv run ampergate check examples/apartment-block.yaml --out out/
- Decision: D-034
- Open/problem: the coordination rule source in the example is illustrative; owner to name the document (e.g. the regulation article) to cite

### 03-voltage-drop — done (1e43e9c)
- What exists: ampergate/calc/vdrop.py (`voltage_drop`, VdItem, VdResult; formula + source in docstring, FORMULA_VERIFIED false), CalcResult.voltage_drop, spec `limits.voltage_drop_pct` (VdLimit with scope), rule AG-VD-001, Report.not_calculated + summary line
- Next step will use: calc.selection.items[id] (breaker, cable) and calc.voltage_drop.items[id] for riser labels; calc.panels[id].demand_w/current_a
- Run: uv run ampergate calc examples/apartment-block.yaml --out out/
- Decision: D-035

### 04-riser-layout — done (2b236b0)
- What exists: ampergate/layout/riser.py (`layout_riser(spec, calc) -> Drawing`, tidy subtree intervals), layout/riser.yaml (grid), CLI `riser --out` (AGD + en/tr SVG), goldens tests/golden/apartment-block.riser.*
- Next step will use: Drawing from `layout_riser`, roles -> layers, symbols -> blocks, Text box_w for width factor
- Run: uv run ampergate riser examples/apartment-block.yaml --out out/ && bash scripts/preview.sh out/riser.tr.svg
- Decision: D-036
- Preview (tr): 686 x 243 mm sheet; supply label over main panel; bus with 11 feeders (10 flats + common), each with breaker, meter, 3-4 labels; lift under common; title block bottom right. Meter later moved below labels (riser.yaml) after the preview showed label/meter contact.

### 05-dxf-renderer — done (f8c57ad)
- What exists: ampergate/render/dxf.py (`render_dxf(drawing, lang, style, spec_json)`, `read_payload(doc)`), style.yaml `dxf.layers`, `render --format dxf`, `riser` also writes riser.{en,tr}.dxf, rules `canonical_json(spec)`, golden hashes tests/golden/*.dxf.sha256
- Next step will use: `render_svg`/`render_dxf` for AGD tables (Table item), canonical_json for payload; openpyxl to add
- Run: uv run ampergate riser examples/apartment-block.yaml --out out/
- Decision: D-037
- Open/problem: DXF text font is a name only (DejaVuSans.ttf); owner's CAD may substitute; owner to name preferred layer names/font

### 06-tables — done (c273d07)
- What exists: ampergate/layout/tables.py (`build_tables`, `layout_tables`, `format_cell`), layout/tables.yaml (columns, page grid), render/xlsx.py (`render_xlsx`), CLI `tables --lang --out` (AGD/SVG/DXF per page + XLSX), goldens load-schedule-1/voltage-drop-1 AGD + xlsx sha256; DXF class-order fix
- Next step will use: commands validate, calc, check, riser, tables; scripts/gate_phase0.py as the pattern for gate_phase1.py
- Run: uv run ampergate tables examples/apartment-block.yaml --lang tr --out out/
- Decision: D-038, D-039
- Preview (tr, voltage-drop page 2): title with page 2/2, 9 columns with Turkish headers, 36 rows, four notes (draft, illustrative pack, formula unverified, limits unverified)

### 07-phase1-gate — done (cf9033c)
- What exists: scripts/gate_phase1.py (25 items, in CI), evals/phase1_gate.json (PASS, reference project: synthetic only), docs/steps/phase-2/01..06, phase-end report
- Next step will use: rules/builtin.py `run_checks`, spec `limits` (D-026), Finding fields, profile name in `project.profile`
- Run: uv run python scripts/gate_phase1.py
- Decision: none new; phase 2 steps 02, 03, 05 stop and ask the owner

## Phase 1 — Riser diagram

| Step | State | Commit |
| --- | --- | --- |
| [01-data-packs](steps/phase-1/01-data-packs.md) | done | 24f083c |
| [02-cable-breaker-selection](steps/phase-1/02-cable-breaker-selection.md) | done | 8b0e271 |
| [03-voltage-drop](steps/phase-1/03-voltage-drop.md) | done | 1e43e9c |
| [04-riser-layout](steps/phase-1/04-riser-layout.md) | done | 2b236b0 |
| [05-dxf-renderer](steps/phase-1/05-dxf-renderer.md) | done | f8c57ad |
| [06-tables](steps/phase-1/06-tables.md) | done | c273d07 |
| [07-phase1-gate](steps/phase-1/07-phase1-gate.md) | done | cf9033c |
