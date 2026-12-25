# 01 — Plumbing risers in the spec and fixture data

**Goal:** The spec lists plumbing risers (cold water, hot water, drainage) with fixtures per panel template or panel; fixture units and pipe size steps come from a data pack.

**To do**
- Spec `plumbing.risers[]`: id, kind cold-water|hot-water|drainage, name, head (default root panel), fixtures {template-or-panel: {fixture-type: count}}; expanded per concrete panel like weak current (the panel tree stands for the spaces).
- Data pack file `plumbing.yaml`: fixture_types (supply_units, drainage_units, source per row) and pipe size steps per service (DN, max units, source); illustrative pack only, invented values.
- check_pack: fixture keys exist; risers' kind has size steps.
- Example: cold water and drainage risers for the flats and the common area.

**Done when:** example validates; unknown fixture rejected; check clean; pushed.

**Out of scope:** units from TS EN 806-3 / EN 12056-2 (copyrighted tables; the owner supplies a pack), flow rates, pressure loss, pumps, tanks.
