# 04 — Fix loop on findings

**Goal:** Findings carry enough structure for an agent to propose a spec patch, and a loop applies and re-checks.

**To do**
- For each rule id, a machine-readable hint of which spec fields affect it (data, not code).
- `ampergate fix-plan <spec>`: findings with candidate fields; never applies changes on its own.
- A scripted loop for tests: apply a given patch list, re-check, report finding deltas.

**Done when:** check clean; loop tests on seeded faults pass; pushed.

**Out of scope:** automatic design decisions (the engineer decides).
