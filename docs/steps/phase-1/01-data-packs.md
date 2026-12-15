# 01 — Data packs

**Goal:** Table data (cable ampacity, conductor resistance, breaker series) loaded from data packs with source, license and verified flag.

**To do**
- `ampergate/data/model.py` and `load.py`: pack.yaml (name, version, source, license, verified, illustrative) and table files per data/README.md; a pack without source or license does not load.
- Tables: cable types (conductor, insulation, cores), ampacity by cross-section mm2 and installation method key, conductor resistance (and reactance if given) per km, breaker rated currents and curves.
- `data/illustrative/`: a made-up pack for tests only (`illustrative: true`, `verified: false`), values plainly invented and marked so; never copied from a standard or catalogue.
- Owner sample values (D-020): if supplied, `data/owner-sample/` with their source; else note "not supplied" and continue with the illustrative pack.
- Spec: `project.data_pack` selects a pack; feeder/circuit `installation` keys must exist in the pack (validation error otherwise).
- `ampergate data list|show <pack>`: pack header and table sizes.
- Tests: load, missing source/license rejected, unknown installation key error, reports show "illustrative"/"unverified".

**Done when:** check clean; example uses the illustrative pack; pushed.

**Out of scope:** selection logic (02), any standard table content.
