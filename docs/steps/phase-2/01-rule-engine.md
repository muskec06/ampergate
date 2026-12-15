# 01 — Rule engine

**Goal:** Limits and checks as data: rules/*.yaml with a schema, a profile that selects rule files and a data pack, and an engine that produces findings.

**To do**
- `ampergate/rules/model.py`: Rule (id, severity, quantity it checks, comparison, limit value + unit, applies-to selector: element kind / scope, `source` (document, year, article/table), `verified`); Profile (name, rule files, data pack).
- `ampergate/rules/engine.py`: evaluate rules against calc results; quantities are named outputs of calc (imbalance_pct, drop_pct, cumulative_pct, breaker/cable inequalities, min cross-section).
- Move the spec `limits` checks (AG-BAL, AG-SEL, AG-VD) onto the engine; spec `limits` stay as project-level overrides with their own source (D-026); a finding records which (profile or spec) supplied the limit.
- `rules/illustrative/` profile reproducing the example's illustrative limits; `project.profile` selects it; unknown profile is an error.
- `ampergate rules list|show <profile>`.
- Tests: rule schema errors, engine results equal the current findings golden (no behaviour change), override precedence.

**Done when:** check clean; findings golden unchanged except the limit-origin field; pushed.

**Out of scope:** any real regulation value (02), distribution-company fields (03).
