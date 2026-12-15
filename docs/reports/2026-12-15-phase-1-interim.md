# ampergate progress report — 2026-12-15 — phase 1 interim

## Summary
Phase 1 steps 01–04 are done: data packs, cable and breaker selection, voltage drop and the
riser diagram layout. The example now goes spec -> calc (loads, selection, drop) -> findings ->
riser AGD -> SVG in both languages. All table data is the invented illustrative pack, so every
selection, drop and finding is marked illustrative/unverified; no real project has been compared.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-data-packs | 24f083c | pack model, search path, illustrative pack, `data list/show` |
| 02-cable-breaker-selection | 8b0e271 | I_B <= I_n <= I_z selection and checks, enabled only by a cited rule (AG-SEL-001..005) |
| 03-voltage-drop | 1e43e9c | per-element and cumulative drop, limits with scope (AG-VD-001), formula unverified |
| 04-riser-layout | see STATUS | top-down panel tree with feeder labels, no overlaps, golden AGD/SVG |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 134 / green | 94 | green |
| CI on main | green (last run before this push) | green | green |
| Golden cases (synthetic / real projects) | 1 example (calc, findings, summaries, riser AGD + 2 SVG) + AGD sample / 0 | 1 / 0 | real project by phase 1 gate |
| Limits in rule files (verified / total) | 0 / 0 (example: 4 illustrative limits + 1 illustrative rule ref) | 0 / 0 | all verified |
| Full pipeline run time on the example | 0.26 s (`riser`) | 0.2 s | < 5 s |

## New decisions
- D-032 pack search path; D-033 illustrative values, owner sample not supplied
- D-034 selection rules; D-035 voltage-drop formula (cited, unverified) and limit scope
- D-036 riser layout as a top-down panel tree

## Risks and open points
- No owner data yet: ampacities, formula source confirmation, limits, drawing conventions -> owner.
- Riser layout is generic (no floors); a real kolon şeması convention may need floor bands -> owner sample drawing.
- Wide buildings give long sheets (686 mm for 11 feeders); paper size and splitting rules -> owner.

## Next
- 05 DXF renderer, 06 tables (DXF + XLSX), 07 phase 1 gate
- Needed from the user: see "Open items" in STATUS
