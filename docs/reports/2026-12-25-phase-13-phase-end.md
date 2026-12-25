# ampergate progress report — 2026-12-25 — phase 13 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 13 (plumbing risers) is done; the phase 13 gate passes (10 items, ~7 s). The spec lists
cold-water, hot-water and drainage risers with fixtures per space; ampergate sums units along the
riser, picks the pipe step from a data pack and draws one riser sheet per riser. The only pack is
illustrative (invented values); standard tables are not in the repo.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 13/01 plumbing-model | 4121c65 | Spec `plumbing.risers[]`; pack `plumbing.yaml` (fixtures, pipe steps). |
| 13/02 plumbing-sizing | b3eaf5c | Cumulative units, DN per segment, AG-PL-001, plumbing table. |
| 13/03 plumbing-riser | 56771ba | Riser sheet per riser on a shared tree layout (weak current too). |
| 13/04 phase13-gate | see STATUS | Gate over hand cases, seed and drawing determinism. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 320 / green | 312 | green |
| CI on main | green to 12/04; phase 13 pushes run in CI | green | green |
| Gates PASS | phases 0-13 | 0-12 | all |
| Seeded faults detected | 33 / 33 | 32 / 32 | all |
| Limits in rule files (verified / total) | 0 / 7 illustrative, 0 / 14 tr-interior | same | all verified |

## New decisions
- D-087 phase 13 scope; D-088 spec and pack model; D-089 sizing; D-090 shared tree riser sheet.

## Open owner items (full list in STATUS "Open items")
- Licensed plumbing data pack (fixture units, pipe steps) with recorded source.
- Phase 12: transformer loading limit, MV checks; phase 11: weak-current minimums.
- Phases 9-10: supply fault level, generator catalogue; earlier: regulation limits (D-043).

## Next
- All listed candidates are done; owner names a new phase or supplies data for open items.
