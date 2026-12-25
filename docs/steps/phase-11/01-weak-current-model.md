# 01 — Weak-current systems in the spec

**Goal:** The spec lists the weak-current systems (data, telephone, TV/SAT, intercom, fire alarm, CCTV) and how many outlets each panel space gets, reusing the panel tree and templates as the building structure.

**To do**
- Spec `weak_current.systems[]`: id, kind, optional name, `head` (panel where the head end sits, default the root panel), `outlets` (key: panel template name or panel id -> count; a panel id wins over its template), optional `cable` label (text, as given) and `outlet_allowance_m` (cable per outlet, cited when given).
- Expansion to outlets per concrete panel; validation (unknown keys, head not an ancestor of a panel with outlets); i18n.

**Done when:** example spec with two systems validates and expands; check clean; pushed.

**Out of scope:** quantities and tables (02), drawings (03), plumbing risers, regulation minimums (no cited source yet).
