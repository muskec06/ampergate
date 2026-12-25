# 04 — Simplified selectivity check

**Goal:** For each upstream/downstream protective pair, report whether selectivity is shown by the simplified checks, and where manufacturer tables are needed.

**To do**
- Overload zone: rated current ratio upstream/downstream against a ratio from the rule file (cited, unverified).
- Short-circuit zone: current selectivity up to the upstream instantaneous trip current; when Ik3max at the downstream device is higher, report "needs manufacturer selectivity table".
- Rule AG-SEL-101 (warning) and AG-SEL-102 (info); selectivity table; seeded fault.

**Done when:** hand-checked pairs; seed detected; check clean; pushed.

**Out of scope:** energy selectivity, time-current curve plots, vendor selectivity tables.
