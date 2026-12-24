# Phase 5 history

Older handoff notes.

### 01-module-counting — done (bf39dda)
- What exists: ampergate/calc/modules.py (`count_modules`, `ModulesResult`, `PanelModules`), CalcResult.modules; pack `device_modules` (data/model.py `DeviceModules`, data/illustrative/modules.yaml); rule check `panel_spare_pct` (illustrative IL-SPARE 20 %); panel_modules table; tests/test_modules.py
- Next step will use: `calc.modules.panels[id].total_modules`, `spec.limits.panel_spare_pct`
- Run: uv run ampergate tables examples/apartment-block.yaml --out out/
- Decision: D-053; tr-interior has no spare rule (no source yet)
