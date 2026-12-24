# 01 — Module counting from poles

**Goal:** Each panel knows how many DIN-rail modules its devices need.

**To do**
- Data pack `device_modules`: device kind and poles -> module width (illustrative pack values, marked as such; real widths come from catalogue data with a recorded licence).
- calc: modules per panel from its breakers, RCDs, meter and other spec devices; spare modules from a spec/profile spare ratio with source.
- Panel module table (AGD + XLSX sheet), i18n, tests.

**Done when:** check clean; hand cases pass; pushed.

**Out of scope:** enclosure choice (02), row layout (03).
