# Phase 9 — Short-circuit and selectivity (history)

### 01-supply-impedance — done (feed023)
- What exists: spec `SupplySource` (supply.source network|transformer), ampergate/calc/shortcircuit.py (`impedances`, `source_impedance`, `Impedance`, `ScImpedances`, C_MAX/C_MIN, METHOD_SOURCE); example has a 10 kA illustrative network source; tests/test_shortcircuit.py
- Next step will use: `impedances(spec, calc.selection, pack).at[eid]` (cumulative R, X), `C_MAX`
- Run: uv run pytest -q tests/test_shortcircuit.py
- Decision: D-069 (phase 9 chosen), D-070

### 02-max-fault-currents — done (08b39f9)
- What exists: shortcircuit.py `short_circuit` -> `ShortCircuitResult` (ik3max_ka per panel, `FaultPoint` per device), `ik3max_ka`; CalcResult.short_circuit; BreakerSeries.breaking_ka; rules AG-SC-001/003 (+ fix hints, `supply` section kind); table short_circuit (XLSX sheet, report); seed sc-breaking-exceeded
- Next step will use: `impedances(...).at[circuit id]` (circuit end), `C_MIN`, `FaultPoint`, table short_circuit for new columns
- Run: uv run ampergate check examples/apartment-block.yaml --out out/
- Decision: D-071

## Phase 9 — Short-circuit and selectivity

Chosen by the agent on the owner's delegation (D-069). Remaining later candidates: weak-current
and plumbing riser diagrams, MV/transformer single-line diagram, generator sizing.

| Step | State | Commit |
| --- | --- | --- |
| [01-supply-impedance](steps/phase-9/01-supply-impedance.md) | done | feed023 |
| [02-max-fault-currents](steps/phase-9/02-max-fault-currents.md) | done | 08b39f9 |
| [03-min-fault-disconnection](steps/phase-9/03-min-fault-disconnection.md) | done | 166b942 |
| [04-selectivity](steps/phase-9/04-selectivity.md) | done | 6627059 |
| [05-phase9-gate](steps/phase-9/05-phase9-gate.md) | done | (see note) |
| deferred: [phase-2/05-first-audit](steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |
