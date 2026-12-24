# 01 — Rooms in the spec and a luminaire data pack

**Goal:** The spec can describe rooms for lighting; luminaires come from a data pack.

**To do**
- Spec section `rooms` (reserved since phase 0): id, name, length/width/height (m), working plane height, required illuminance with its source (or reference to a profile rule), surface reflectances, luminaire type key, maintenance factor with source.
- Data pack `luminaire_types` (key -> description, luminous flux lm, power W, utilisation factor table or method inputs); illustrative pack values only, marked as such.
- Profile rule data for required illuminance by room use: STOP AND ASK whether the owner supplies the source (TS EN 12464-1 is copyrighted: values only with owner permission and source) or the agent gathers and flags (D-043).
- Validation errors through i18n; docs/spec.md; tests.

**Done when:** check clean; example has rooms; pushed.

**Out of scope:** calculations (02), placement on floor plans (out of product scope).
