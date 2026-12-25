# ampergate progress report — 2026-12-25 — phase 8 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 8 (main panel) is done, and with it the scheduled plan (phases 0-8). The phase 8 gate
passes (12 items, ~5 s). Everything runs on illustrative data: no limit, formula or catalogue
value is confirmed by the owner yet, and reports mark them unverified.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 8/05 phase8-gate | see STATUS | Gate over catalogue, hand cases, seeds and the main panel drawing. |
| 8/01–8/04 | 957175a..9c4965a | See the phase 8 interim report. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 269 / green | 269 | green |
| CI on main | green to 8/04 (8/05 runs on push) | green | green |
| Gates PASS | phases 0-8 | 0-7 | all |
| Seeded faults detected | 25 / 25 | 25 / 25 | all |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |

## New decisions
- None since the interim report (D-065..D-068 are listed there).

## Open owner items (full list in STATUS "Open items")
- Regulation limits and demand rules (D-043, docs/research/limits-tr-eu.md); BEDAŞ title block.
- Formula references: voltage drop (D-035), lumen method (D-050), heat loss (D-067).
- Lightning option A (D-052); spare ratio and enclosure/module catalogue data (D-053, D-054).
- Vendor catalogues: first vendors, licence or private packs (D-065).
- Import: real riser DXF files; own vs cumulative voltage drop (D-064); DWG converter licence.
- One approved real project for the first audit (phase 2/05, deferred).

## Next
- Owner picks a later candidate: short-circuit and selectivity, weak-current/plumbing risers,
  MV/transformer single-line diagram, or generator sizing.
- Needed from the user: the choice above, and data for the open items.
