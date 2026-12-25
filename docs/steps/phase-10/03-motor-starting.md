# 03 — Largest motor start

**Goal:** Check that the chosen set can start the largest backed motor with the other backed load running.

**To do**
- Starting kVA of a motor circuit = installed W / power factor x motor_start_multiple (spec, cited; check not run without it).
- Load during start = running kVA of the other backed loads + largest starting kVA; compared with the set's motor_start_kva (catalogue, with its dip_pct).
- Rule AG-GEN-002 (warning); columns in the generator table; seeded fault.

**Done when:** hand-checked case; seed detected; check clean; pushed.

**Out of scope:** transient simulation, soft starters and VFD models.
