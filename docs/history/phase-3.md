# Phase 3 history

Older handoff notes.


### 01-site-compensation-spec — done (e8d21b4)
- What exists: spec `Site`/`SoilResistivity`, `Earthing`/`Electrode` (types rod, strip, plate, ring, foundation), `Compensation` (panel, target_power_factor + source, step_series, existing_kvar) in ampergate/spec/model.py; checks in expand.py `_check_site`; both examples carry illustrative values
- Next step will use: `spec.compensation`, `calc.panels[panel].demand_w` and power factor; `spec.earthing.electrodes`, `spec.site.soil_resistivity`
- Run: uv run pytest -q tests/test_spec.py -k site
- Decision: D-046 (electrodes in `earthing`, not `site`)
