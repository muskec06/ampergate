# ampergate progress report — 2026-12-24 — phase 4 phase-end

## Summary
Phase 4 is done. Both examples now produce lumen-method lighting results, lightning-protection
quantities with a roof-plan scheme, and one calculation report (HTML + XLSX) holding every table
and all sources. The gate passed 20 items with byte-identical output across two runs. Every design
value and formula remains unverified (D-043); lightning option A was chosen by the agent at the
owner's request (D-052).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 04-lightning-drawing | 3deb04a | roof-plan scheme with mesh lines and down conductors |
| 06-phase4-gate | see STATUS | gate in CI, phase 5 step files, this report |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 216 / green | 216 | green |
| CI on main | green (last checked b718dc8) | green | green |
| Seeded faults detected | 21 / 21 | 21 / 21 | all |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |
| Phase 4 gate: two passes, 2 examples | 26.8 s | 26 s (phase 3) | < 30 s |

## New decisions
- D-052 lightning option A with cited level values, geometry only (since the interim report)

## Risks and open points
- Nothing in phases 2-4 is confirmed by the owner yet: limits, demand rules, formulas (compensation, earthing, lumen) and all design values.
- Gate run times approach 30 s each; CI now runs five gates.
- Phase 5 needs real module widths and enclosure data; catalogue data needs a licence decision.

## Next
- Phase 5: module counting, enclosure selection, row layout, panel front view, BOM and labels, gate
- Needed from the user: catalogue source for module widths and enclosures (or approval to keep illustrative data); spare ratio source; the confirmations listed above
