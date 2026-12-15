# 03 — Voltage drop

**Goal:** Voltage drop per feeder and circuit, cumulative from the supply, checked against a limit given as data.

**To do**
- `ampergate/calc/vdrop.py`: single- and three-phase formulas with resistance (and reactance when the pack has it) per length; formulas and their source written in the docstring. The formula source must be a document the owner confirms; until then the result is marked unverified.
- Length: feeder.length_m, circuit.length_m; missing circuit length -> not calculated, listed in the summary.
- Cumulative drop = sum along the path from the root panel; percent of nominal voltage (phase or line, per formula).
- Limits (feeder, final circuit, lighting/other if the owner's source separates them) in spec `limits` with source and verified; AG-VD-001 findings; skipped when no limit.
- Tests: hand-calculated cases in docstrings; golden calc.json and findings.json updated.

**Done when:** check clean; example has drop values for every element with a length; pushed.

**Out of scope:** rule profiles (phase 2), table layout (06).
