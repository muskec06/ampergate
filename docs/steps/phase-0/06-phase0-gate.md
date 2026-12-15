# 06 — Phase 0 gate

**Goal:** Prove the foundation end to end and prepare phase 1.

**To do**
- `scripts/gate_phase0.py` -> `evals/phase0_gate.json`: on examples/apartment-block.yaml run validate, calc, check (en and tr) and render the sample AGD; record pass/fail per item, run time and file hashes; run twice and compare hashes.
- Gate criteria: all commands exit as expected; outputs identical across two runs; i18n key sets equal; CI green on main (check with `gh run list --limit 1` when available, otherwise note "not checked").
- Add the gate script to CI.
- Write docs/steps/phase-1/*.md from docs/PROJECT.md section 7 and build the phase 1 table in STATUS; move phase 0 handoff notes to docs/history/phase-0.md.
- Phase-end report in docs/reports/ (TEMPLATE.md format).
- List what phase 1 needs from the owner (reference project, drawing conventions) under "Open items".

**Done when:** gate PASS recorded; phase 1 step files exist; report written; pushed.

**Out of scope:** any phase 1 feature.
