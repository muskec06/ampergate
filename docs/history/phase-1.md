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
