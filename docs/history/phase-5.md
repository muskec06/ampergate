# Phase 5 history

## Phase 5 — Modular panel

| Step | State | Commit |
| --- | --- | --- |
| [01-module-counting](../steps/phase-5/01-module-counting.md) | done | bf39dda |
| [02-enclosure-selection](../steps/phase-5/02-enclosure-selection.md) | done | da95d9a |
| [03-row-layout](../steps/phase-5/03-row-layout.md) | done | a601280 |
| [04-panel-front-view](../steps/phase-5/04-panel-front-view.md) | done | 469dd6d |
| [05-bom-labels](../steps/phase-5/05-bom-labels.md) | done | b358623 |
| [06-phase5-gate](../steps/phase-5/06-phase5-gate.md) | done | 9174440 |
| deferred: [phase-2/05-first-audit](../steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

Older handoff notes.

### 01-module-counting — done (bf39dda)
- What exists: ampergate/calc/modules.py (`count_modules`, `ModulesResult`, `PanelModules`), CalcResult.modules; pack `device_modules` (data/model.py `DeviceModules`, data/illustrative/modules.yaml); rule check `panel_spare_pct` (illustrative IL-SPARE 20 %); panel_modules table; tests/test_modules.py
- Next step will use: `calc.modules.panels[id].total_modules`, `spec.limits.panel_spare_pct`
- Run: uv run ampergate tables examples/apartment-block.yaml --out out/
- Decision: D-053; tr-interior has no spare rule (no source yet)

### 02-enclosure-selection — done (da95d9a)
- What exists: pack `enclosures` (data/model.py `Enclosure`, data/illustrative/enclosures.yaml), panel/template `enclosure` key checked against the pack; calc/modules.py `choose_enclosure`, PanelModules.enclosure/capacity/enclosure_given; AG-ENC-001/002/003 (rules/builtin.py `_enclosures`); table columns; seeds 23/23
- Next step will use: `calc.modules.panels[id]` (devices in order, enclosure), `pack.enclosures[key]` (rows, modules_per_row)
- Run: uv run ampergate check examples/apartment-block.yaml --out out/
- Decision: D-054

### 03-row-layout — done (a601280)
- What exists: ampergate/layout/rows.py (`layout_rows`, `place_units`, `PanelRows`, `Slot`), layout/rows.yaml rules; AG-ROW-001 (rules/builtin.py `_rows`); tests/test_rows.py
- Next step will use: `layout_rows(spec, calc, pack)[panel_id].rows` (slots with start, modules, kind, element_id), `modules_per_row`, pack enclosure rows
- Run: uv run pytest -q tests/test_rows.py
- Decision: D-055

### 04-panel-front-view — done (469dd6d)
- What exists: ampergate/layout/panel_front.py (`layout_panel_front`), layout/panel_front.yaml (schematic module width, row pitch), CLI `panels --out` (one AGD/SVG/DXF set per panel with an enclosure); goldens apartment-block.panel-main.*, panel-common.tr.svg
- Next step will use: `calc.modules`, `layout_rows`, `calc.selection.items[id].breaker/cable` for the BOM
- Run: uv run ampergate panels examples/apartment-block.yaml --out out/
- Decision: front view is schematic (not to scale); labels vertical; rail drawn only where no device covers it

### 05-bom-labels — done (b358623)
- What exists: ampergate/layout/bom.py (`build_bom`: tables `bom`, `labels`), appended in `build_tables` when a data pack is set; i18n bom.*, label.*; tests in test_tables.py
- Next step will use: CLI `panels`, `tables`, `report` outputs for the phase 5 gate
- Run: uv run ampergate tables examples/apartment-block.yaml --out out/
- Decision: D-056; interim report docs/reports/2026-12-24-phase-5-interim.md
