# Phase 9 — Short-circuit and selectivity (history)

### 01-supply-impedance — done (feed023)
- What exists: spec `SupplySource` (supply.source network|transformer), ampergate/calc/shortcircuit.py (`impedances`, `source_impedance`, `Impedance`, `ScImpedances`, C_MAX/C_MIN, METHOD_SOURCE); example has a 10 kA illustrative network source; tests/test_shortcircuit.py
- Next step will use: `impedances(spec, calc.selection, pack).at[eid]` (cumulative R, X), `C_MAX`
- Run: uv run pytest -q tests/test_shortcircuit.py
- Decision: D-069 (phase 9 chosen), D-070
