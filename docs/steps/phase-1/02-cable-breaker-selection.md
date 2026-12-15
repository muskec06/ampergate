# 02 — Cable and breaker selection

**Goal:** For every feeder and circuit without a given cable/breaker, select them from the data pack; check given ones.

**To do**
- `ampergate/calc/select.py`: design current from calc (step 0/02); breaker = smallest rated current >= design current from the pack series; cable = smallest cross-section whose ampacity (installation method key) >= breaker rated current. Correction factors only if the pack or spec gives them with a source.
- Selection rule (the inequalities) and any minimum cross-section are data with a source (rule file stub or spec `limits`); do not invent minimums.
- Given cable/breaker in the spec: parsed as pack keys; findings when they fail the same inequalities (rule ids AG-SEL-001...).
- calc.json gains per element: breaker, cable, ampacity, with pack name and verified flag.
- Tests: hand-worked selections against the illustrative pack; golden calc.json updated.

**Done when:** check clean; example feeders and circuits all have a selection; pushed.

**Out of scope:** voltage drop (03), short-circuit and selectivity.
