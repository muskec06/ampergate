# ampergate progress report — 2026-12-25 — phase 10 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 10 (generator sizing) is done; the phase 10 gate passes (9 items, ~6 s). The example backs
the common-area panel with an invented 20 kVA set; table, findings and a single-line diagram are
produced. All generator data and inputs are illustrative and unverified.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 10/05 phase10-gate | see STATUS | Gate over hand cases, phase 10 seeds and diagram determinism. |
| 10/01–10/04 | dff4b9b..bc083e2 | See the phase 10 interim report. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 293 / green | 293 | green |
| CI on main | green to 9/05; phase 10 pushes run in CI | green | green |
| Gates PASS | phases 0-10 | 0-9 | all |
| Seeded faults detected | 30 / 30 | 30 / 30 | all |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |

## New decisions
- None since the interim report (D-074..D-078 are listed there).

## Open owner items (full list in STATUS "Open items")
- Generator catalogue, site derating, motor start multiple; demand factor for backed panels.
- Phase 9: supply fault level letter, short-circuit assumptions, selectivity ratio source.
- Earlier items unchanged: regulation limits (D-043), formula references, catalogues, real DXFs.

## Next
- Owner picks or delegates a later candidate: weak-current/plumbing risers or MV/transformer
  single-line diagram.
