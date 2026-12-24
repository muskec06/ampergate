# Phase 3 history

Older handoff notes.


### 01-site-compensation-spec — done (e8d21b4)
- What exists: spec `Site`/`SoilResistivity`, `Earthing`/`Electrode` (types rod, strip, plate, ring, foundation), `Compensation` (panel, target_power_factor + source, step_series, existing_kvar) in ampergate/spec/model.py; checks in expand.py `_check_site`; both examples carry illustrative values
- Next step will use: `spec.compensation`, `calc.panels[panel].demand_w` and power factor; `spec.earthing.electrodes`, `spec.site.soil_resistivity`
- Run: uv run pytest -q tests/test_spec.py -k site
- Decision: D-046 (electrodes in `earthing`, not `site`)

### 02-reactive-power — done, draft (3dc97ee)
- What exists: ampergate/calc/compensation.py (`compensate`, `choose_steps`, CompResult; formula + source in docstring, unverified), CalcResult.compensation, pack `capacitor_series` (data/illustrative/capacitors.yaml), check `reactive_ratio_pct` with `min_va` bands (TR-REACT-SMALL 33 %, TR-REACT-LARGE 20 %), findings AG-COMP-001/002, compensation table (AGD pages + XLSX sheet)
- Next step will use: `calc.compensation` (steps_var, bank_var, series, panel) for the compensation panel diagram
- Run: uv run pytest -q tests/test_compensation.py
- Decision: D-047; reactive limits read from an EMO paper citing the repealed Müşteri Hizmetleri Yönetmeliği; current EPDK article to confirm; capacitive limit not checked
