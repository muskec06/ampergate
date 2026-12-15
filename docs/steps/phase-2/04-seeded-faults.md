# 04 — Seeded-fault evaluation

**Goal:** Measure how well the checks catch known errors.

**To do**
- `eval/seeded/`: variants of the example spec, each with one injected fault (undersized cable, oversized breaker, long feeder, missing length, unbalanced phases, wrong pack key, ...) and the expected rule id and element.
- `scripts/eval_seeded.py` -> `eval/reports/YYYY-MM-DD-seeded.md`: detected / missed / false positives per rule.
- Tests: every seeded fault detected by its rule; the clean example has no false positive.

**Done when:** check clean; eval report written; pushed.

**Out of scope:** real-project audit (05).
