# ampergate progress report — 2026-12-25 — phase 15 phase end

## Summary
Phase 15 (drawing quality) is done; its gate passes (27 items, ~1 s). All sheets share one drawing
language: risers as sections through the building, one-line diagrams with symbols, panel fronts with
device lists, tables that use the paper. The two example sets shrank from 63 sheets to 26. Main
finding: a sheet-fill number and looking at the pictures found faults the overlap checks did not.

## Finished steps (since the interim report)
| Step | Commit | One sentence |
| --- | --- | --- |
| 04b-single-line | 43408a9 | Substation, standby, compensation and earthing on one layout engine |
| 05a-panel-fronts | fa2336c | Device faces and lists; ten equal flats share one type sheet |
| 05b-tables-and-plan | a5e6466 | Rows in columns, shared result sheets, roof plan with dimensions |
| 06-phase15-gate | see STATUS | Gate by numbers; broken notes, small panels share a sheet |

## Measurements (both examples, generic title block)
| Metric | Value | Before phase 15 | Target |
| --- | --- | --- | --- |
| Sheets: apartment / office | 20 / 6 | 46 / 17 | fewer |
| Paper area of both sets | 4.2 m2 | 7.6 m2 | less |
| Mean sheet fill (10 mm squares touched) | 0.48 | 0.22 | >= 0.35 per set |
| Smallest text | 2.0 mm | not checked | >= 2.0 mm |
| Tests | 375 passed | 338 | green |
| Phase gates / seeded faults | 0-15 PASS / 35 of 35 | 0-14 / 35 of 35 | all |

## New decisions
- D-103 one-line layout; D-104 panel types; D-105 tables; D-106 text lines, panel sheets, quality limits

## Risks and open points
- The limits of the gate are our own drawing rules; no approved sheet was available for comparison.
- The cover, the main-panel sheet and the one-line sheets stay light when the project is small.

## Next
- Owner names a new phase or supplies an approved project, a BEDAŞ title block and a cable catalogue.
