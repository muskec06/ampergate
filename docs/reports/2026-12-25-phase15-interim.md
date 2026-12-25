# ampergate progress report — 2026-12-25 — phase 15 interim

## Summary
The drawings were correct but looked like forms. The risers are now sections through the building, and every
sheet has a new title block and the set a new cover. Main finding: the automatic overlap checks missed two
trunks merged into one line; looking at the picture found it, and a test now covers it.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-levels-and-roles | 6e34385 | Spec knows storeys; drawing roles for bands, busbars, text ranks |
| 02-riser-by-storeys | 6e34385 | Power riser as a section with busbar and one lane per feeder |
| 03-title-block-cover | 29392b1 | Title block in cells, revision table, balanced cover |
| 04a-tree-risers | (see note) | Weak-current and plumbing risers in the same style |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Tests | 348 passed | 338 | green |
| Phase gates 0-14 | 15 PASS | 15 PASS | green |
| Seeded faults | 35/35 | 35/35 | all |
| Apartment set | 46 sheets | 46 | shorter (step 05) |
| Real projects | 0 | 0 | 1 |

## New decisions
- D-098 storeys in the spec; D-099 drawing roles; D-100 power riser; D-101 title block; D-102 other risers

## Risks and open points
- The style is our own and was not compared with an approved sheet -> owner supplies a sample
- Tables still leave A2 sheets half empty -> step 05

## Next
- 04b single-line diagrams, 05 panel fronts, type sheets and tables, 06 phase gate
- Needed from the user: one approved riser sheet and a BEDAŞ title block, when available
