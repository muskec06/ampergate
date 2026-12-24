# Phase 5 history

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
