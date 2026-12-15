# 07 — Phase 1 gate

**Goal:** Riser diagram, load schedule and voltage-drop table end to end; prepare phase 2.

**To do**
- `scripts/gate_phase1.py` -> `evals/phase1_gate.json`: example spec through validate, calc, check, riser, tables in en and tr; all formats; two runs identical; DXF audit clean; run time.
- Reference case: if the owner supplied an approved project, write its spec by hand and compare totals, selections and drops with the approved tables (report differences, do not tune to match). If not supplied, the report says "synthetic only".
- Add the gate script to CI.
- Write docs/steps/phase-2/*.md from docs/PROJECT.md section 7; phase 2 table in STATUS; move phase 1 notes to docs/history/phase-1.md.
- Phase-end report; list what phase 2 needs from the owner (who verifies limits, distribution-company templates).

**Done when:** gate PASS recorded; phase 2 step files exist; report written; pushed.

**Out of scope:** any phase 2 feature.
