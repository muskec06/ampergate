# ampergate progress report — 2026-12-24 — phase 5 interim

## Summary
The modular panel chain exists end to end on illustrative data: module count per panel with a
cited spare ratio, enclosure choice, row layout rules as data, a front view per panel, and a bill
of materials with a label list (tables, XLSX and the calculation report). Module widths and
enclosures are invented test data until the owner supplies catalogue data with a licence.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-module-counting | bf39dda | modules per panel, `panel_spare_pct` rule check, module table |
| 02-enclosure-selection | da95d9a | smallest pack enclosure or the fixed one; AG-ENC-001/002/003 |
| 03-row-layout | a601280 | row rules in rows.yaml; spare fills row ends; AG-ROW-001 |
| 04-panel-front-view | 469dd6d | schematic front view per panel (CLI `panels`) |
| 05-bom-labels | see STATUS | BOM (breakers, meters, cables, enclosures) and label list |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 225 / green | 216 | green |
| CI on main | green (last checked a601280) | green | green |
| Seeded faults detected | 23 / 23 | 21 / 21 | all |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |

## New decisions
- D-053 module count: feeder meter and breaker at the feeder origin; spare from `panel_spare_pct`
- D-054 enclosure choice and findings
- D-055 row layout rules as data

## Risks and open points
- All module widths and enclosures are illustrative; real catalogue data needs a licence decision.
- tr-interior has no spare-ratio rule (no source yet), so TR outputs show no spare.
- The incoming device of each panel is not in the spec yet, so it is not in modules or the BOM.
- Gate run times grow with every table page; watch the 30 s target.

## Next
- 06 phase 5 gate, then phase 6 (agent interface)
- Needed from the user: catalogue source for module widths and enclosures; spare-ratio source; whether panels need an incoming device in the spec
