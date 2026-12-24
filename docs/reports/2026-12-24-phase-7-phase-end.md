# ampergate progress report — 2026-12-24 — phase 7 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 7 (import and audit) is done on synthetic fixtures: own DXF reads back with element ids,
third-party DXF values are extracted by data rules, a draft spec needs confirmation before any
check, and `audit` lists drawing-vs-calculation differences. The phase 7 gate passes (10 items).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 7/05 phase7-gate | see STATUS | Gate over round trip, extraction, draft gate, audit; phase 8 step files. |
| 7/01–7/04 | fa17a47..3701036 | See the phase 7 interim report. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 259 / green | 259 | green |
| CI on main | green to 7/04 (7/05 runs on push) | green | green |
| Own-DXF sheets read back | 31 x 2 examples x 2 languages | - | all |
| Import fixtures (synthetic / real) | 1 / 0 | 1 / 0 | real ones from the owner |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |
| Phase 7 gate run time | 7.7 s | - | < 30 s |

## New decisions
- None since the interim report (D-061..D-064 are listed there).

## Risks and open points
- Extraction tuned to one synthetic layout -> real drawings from the owner needed.
- DWG not supported -> converter and its licence are the owner's decision.
- Phase 8 needs vendor catalogue data -> source and redistribution licence decided by the owner.

## Next
- Phase 8: catalogue model, MCCB dimensions, busbar and heat loss, main panel layout, gate.
- Needed from the user: vendor data source and licence (blocks real data in 8/01); real riser
  DXF files; D-064 answer; regulation confirmations (D-043).
