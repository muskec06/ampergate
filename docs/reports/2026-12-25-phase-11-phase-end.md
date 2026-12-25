# ampergate progress report — 2026-12-25 — phase 11 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 11 (weak-current risers) is done; the phase 11 gate passes (10 items, ~6 s). The spec now
lists weak-current systems with outlets per panel template or panel; ampergate produces a
quantity table and one riser sheet per system. No regulation minimums are checked yet.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 11/01 weak-current-model | 6e382ca | Spec `weak_current.systems[]`, expanded to outlets per panel. |
| 11/02 weak-current-quantities | 4015270 | Outlets, riser and outlet cable estimates; AG-WC-001; table. |
| 11/03 weak-current-riser | 7d4fd51 | Indented tree riser sheet per system (en, tr; SVG, DXF). |
| 11/04 phase11-gate | see STATUS | Gate over hand cases, seed and drawing determinism. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 303 / green | 293 | green |
| CI on main | green to 10/05; phase 11 pushes run in CI | green | green |
| Gates PASS | phases 0-11 | 0-10 | all |
| Seeded faults detected | 31 / 31 | 30 / 30 | all |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |

## New decisions
- D-079 phase 11 scope; D-080 spec model; D-081 quantities (star topology); D-082 riser sheet.

## Open owner items (full list in STATUS "Open items")
- Weak-current minimums source (if they should be checked), cable labels, outlet allowance.
- Phase 10: generator catalogue, derating, motor start data.
- Phase 9: supply fault level letter, short-circuit assumptions.
- Earlier items unchanged: regulation limits (D-043), formula references, catalogues, real DXFs.

## Next
- Owner picks or delegates a later candidate: plumbing risers or MV/transformer single-line.
