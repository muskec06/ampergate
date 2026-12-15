# 02 — Calc core

**Goal:** Installed power, demand power and current for every panel and circuit.

**To do**
- `ampergate/calc/load.py`: installed power per circuit and per panel (sum up the tree); result model keyed by element id.
- Demand (diversity) factors are inputs, not constants: the spec or a profile file gives them, each with `source` and `verified`. With none given, demand = installed and the result says "no demand factor applied".
- Current from power, voltage, phases and power factor (single- and three-phase formulas written in the docstring).
- Phase assignment: keep phases given in the spec; assign the rest to balance; report per-phase load and imbalance percent per panel.
- `ampergate calc <spec.yaml> --out out/` writes `calc.json` (sorted keys, rounded: W 0, A 0.01).
- Tests: hand-calculated cases with the working shown in the docstring; determinism test (two runs, identical bytes).

**Done when:** check clean; calc.json for the example matches a committed golden file; pushed.

**Out of scope:** cable sizing, breaker selection, voltage drop (phase 1), rule limits (phase 2).
