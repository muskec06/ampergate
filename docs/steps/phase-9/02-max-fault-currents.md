# 02 — Maximum three-phase fault current and breaking capacity

**Goal:** Maximum three-phase fault current (c_max) at every panel busbar and circuit start, and a check that each protective device can break it.

**To do**
- Ik3max per panel and per circuit origin from the cumulative impedance (02 uses 01).
- `breaking_ka` (optional) on breaker series; devices already carry it.
- Rule AG-SC-001 (error): device breaking capacity below Ik3max at its location; info when breaking capacity is unknown.
- Short-circuit table (en, tr; XLSX sheet and calculation report); seeded fault.

**Done when:** hand-checked case; seed detected; check clean; pushed.

**Out of scope:** minimum fault and disconnection (03), selectivity (04).
