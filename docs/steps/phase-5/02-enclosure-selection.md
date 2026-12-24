# 02 — Enclosure selection with spare ratio

**Goal:** Choose the smallest enclosure from a data pack that holds the modules plus spare.

**To do**
- Data pack `enclosures`: key -> rows, modules per row, mounting, IP (illustrative values only).
- Selection: smallest enclosure with rows x modules >= required modules x (1 + spare ratio); ties by fewer rows.
- Findings: no enclosure fits; spare below the cited ratio when the spec fixes the enclosure.
- Tests; i18n.

**Done when:** check clean; selection tests pass; pushed.

**Out of scope:** manufacturer catalogues (owner supplies with licence).
