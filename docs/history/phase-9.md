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
| [05-phase9-gate](steps/phase-9/05-phase9-gate.md) | done | c6c8226 |
| deferred: [phase-2/05-first-audit](steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

### 03-min-fault-disconnection — done (166b942)
- What exists: shortcircuit.py `ik1min_a`, THETA_E_C, MIN_SOURCE; `FaultPoint.ik1min_a/instant_trip_a`; BreakerSeries.instant_trip_x (illustrative B 5, C 10, MCCB 10); rule AG-SC-002 (+ fix hints); table columns; seed sc-min-fault-low; 3 older seeds list the new side effect
- Next step will use: `FaultPoint` (location, ik3max_ka, instant_trip_a), selection breaker ratings per element, parent panel chain
- Run: uv run pytest -q tests/test_shortcircuit.py
- Decision: D-072

### 04-selectivity — done (6627059)
- What exists: shortcircuit.py `SelPair` (ratio, current_selective), `ShortCircuitResult.pairs`, `FaultPoint.rated_a`, SEL_SOURCE; profile check `selectivity_ratio` (IL-SELECT 1.6); rules AG-SEL-101/102; table selectivity; seed sel-ratio-low; baseline lists the new example findings; test that rule texts use only element/value/unit (fixed AG-LUX-001)
- Next step will use: `calc.short_circuit` (points, pairs), seeds sc-breaking-exceeded / sc-min-fault-low / sel-ratio-low
- Run: uv run pytest -q tests/test_shortcircuit.py
- Decision: D-073

### 05-phase9-gate — done (c6c8226)
- What exists: scripts/gate_phase9.py (12 items, ~6 s, CI) -> evals/phase9_gate.json; STATUS "After phase 9" with the remaining candidates; phase-9 phase-end report
- Next step will use: owner's choice of a later candidate, or real data for the open items
- Run: uv run python scripts/gate_phase9.py --no-ci-check
- Open: every short-circuit constant and the example fault level are unverified (D-070..D-073)
