# 02 — Continuous sizing

**Goal:** Required apparent power of the backed loads and the smallest generator set from the pack that covers it.

**To do**
- Required kVA = sum of backed panel demand (W / power factor) and backed circuits (installed W / power factor), divided by the derating (1 when absent); nested backed panels counted once.
- Choice: smallest rated_kva at or above; also active power check against rated_kva x rated_power_factor.
- Rule AG-GEN-001 (error): no generator fits; generator table (XLSX sheet, report); seeded fault.

**Done when:** hand-checked case; seed detected; check clean; pushed.

**Out of scope:** motor starting, fuel, transfer switch sizing.
