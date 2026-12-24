# ampergate progress report — 2026-12-24 — phase 3 phase-end

## Summary
Phase 3 is done. Both examples now produce compensation (required kvar, capacitor steps, reactive
ratio check, single-line diagram, table) and earthing outputs (per-electrode resistance from the
earthing regulation's Ek-K, bounds for several electrodes, scheme, table), byte-identical across
runs. The gate passed 18 items; all formulas and limits stay unverified (D-043).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 05-earthing-drawing | 967f52e | earthing scheme and table with formula/soil sources and bounds |
| 06-phase3-gate | see STATUS | gate in CI, 5 new seeds (17/17), phase 4 step files, this report |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 204 / green | 203 | green |
| CI on main | green (last checked 6c5f84d) | green | green |
| Golden cases (synthetic / real projects) | 2 examples, 17 seeds, title block, compensation and earthing drawings / 0 | 12 seeds / 0 | 1 real project |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |
| Gate: two passes over 2 examples, 114 output files | 21.1 s | 8.9 s (phase 2) | < 30 s |

## New decisions
- D-048 earth resistance from ETTY Ek-K with bounds for several electrodes

## Risks and open points
- No earth-resistance limit for TN consumer installations found; AG-EARTH-001 skipped under tr-interior -> owner names the source.
- Reactive limits from a secondary source citing a repealed regulation -> owner confirms the current EPDK article.
- Gate run time grows with drawings (21 s); target < 30 s, watch in phase 4.
- Still no real project compared (phase 2 step 05 deferred).

## Next
- Phase 4: rooms and luminaire pack, lumen method, lightning-protection method (owner chooses), its drawing, one calculation report, gate
- Needed from the user: lightning-protection method and documents; required-illuminance source (TS EN 12464-1 values need permission); luminaire catalogue data if available
