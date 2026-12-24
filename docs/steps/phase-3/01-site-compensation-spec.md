# 01 — Spec sections `site` and `compensation`

**Goal:** The spec can say what phase 3 calculates: site data for earthing and the compensation target.

**To do**
- `site` (reserved since phase 0; D-045 keeps title block data in `document`): soil resistivity (Ω·m) with its source (measurement report or assumed); electrodes (id, type, dimensions) in section `earthing` (D-046).
- `compensation`: target power factor, panel id where the bank sits, capacitor step series name from a data pack, optional existing bank.
- Validation errors through i18n (D-042); docs/spec.md; example extended (illustrative values marked as such).
- Tests: valid/invalid shapes, stable ids for electrodes.

**Done when:** check clean; example validates; pushed.

**Out of scope:** any calculation (02, 04).
