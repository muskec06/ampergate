# ampergate progress report — 2026-12-25 — phase 12 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 12 (MV/LV substation single-line) is done; the phase 12 gate passes (9 items, ~6 s). The
spec gains a `substation` section (MV cells as given, transformer from supply.source); ampergate
reports transformer loading and draws the MV/LV single-line. MV equipment is drawn, not checked.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 12/01 substation-model | 62a4f9d | Spec `substation` and a second example, substation-office. |
| 12/02 transformer-loading | cf14b69 | Loading and LV rated current; AG-TR-001/002; transformer table. |
| 12/03 mv-single-line | d9a4567 | MV busbar, cells, transformer, LV main, LV busbar, feeders (en, tr). |
| 12/04 phase12-gate | see STATUS | Gate over hand case, seed and drawing determinism. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 312 / green | 303 | green |
| CI on main | green to 11/04; phase 12 pushes run in CI | green | green |
| Gates PASS | phases 0-12 | 0-11 | all |
| Seeded faults detected | 32 / 32 | 31 / 31 | all |
| Limits in rule files (verified / total) | 0 / 7 illustrative, 0 / 14 tr-interior | 0 / 6 | all verified |

## New decisions
- D-083 phase 12 scope; D-084 spec model; D-085 transformer loading; D-086 single-line layout.

## Open owner items (full list in STATUS "Open items")
- Cited transformer loading limit (illustrative 80 % now); whether MV cells or protection are checked.
- Phase 11: weak-current minimums source, cable labels, outlet allowance.
- Phases 9-10: supply fault level letter, generator catalogue and motor start data.
- Earlier items unchanged: regulation limits (D-043), formula references, catalogues, real DXFs.

## Next
- Owner picks or delegates: plumbing risers (last candidate), or supplies data for open items.
