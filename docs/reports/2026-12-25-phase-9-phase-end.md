# ampergate progress report — 2026-12-25 — phase 9 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 9 (short-circuit and selectivity) is done; the phase 9 gate passes (12 items, ~6 s). The
example now has a supply fault level, a short-circuit table and a selectivity table. All method
constants and the example fault level are unverified.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 9/05 phase9-gate | see STATUS | Gate over hand cases, phase 9 seeds and report determinism. |
| 9/01–9/04 | feed023..6627059 | See the phase 9 interim report. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 280 / green | 280 | green |
| CI on main | green to 8/05; phase 9 pushes run in CI | green | green |
| Gates PASS | phases 0-9 | 0-8 | all |
| Seeded faults detected | 28 / 28 | 28 / 28 | all |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |

## New decisions
- None since the interim report (D-069..D-073 are listed there).

## Open owner items (full list in STATUS "Open items")
- Supply fault level: distribution company connection letter, or transformer data.
- Short-circuit method and assumptions (D-070..D-072); selectivity-ratio source (D-073).
- Vendor breaking capacities, trip multiples, selectivity tables (private packs, D-065).
- Earlier items unchanged: regulation limits (D-043), formula references, catalogues, real DXFs.

## Next
- Owner picks or delegates a later candidate: weak-current/plumbing risers, MV/transformer
  single-line diagram, or generator sizing.
