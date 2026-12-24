# ampergate progress report — 2026-12-24 — phase 4 interim

## Summary
Lighting, lightning protection and the calculation report exist end to end. Rooms are calculated
by the lumen method; lightning protection (option A, chosen by the agent at the owner's request,
D-052) gives down-conductor count, roof mesh quantities and a roof-plan scheme; one report (HTML +
XLSX) gathers cover data, findings, every table and all sources with their verified flags.
Every design value and formula stays unverified until the owner confirms (D-043).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-rooms-luminaires | 7fd261f | rooms in the spec with cited lux and maintenance factor; luminaire pack |
| 02-lumen-method | ff04661 | lumen method, AG-LUX-001/002, lighting table |
| 05-calculation-report | b718dc8 | report command: HTML and XLSX with cover, findings, tables, sources |
| 03-lightning-method | a58d996 | lightning section, geometric quantities, AG-LPS-001/002, table |
| 04-lightning-drawing | see STATUS | roof-plan scheme with mesh and down conductors |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 216 / green | 204 | green |
| CI on main | green (last checked b718dc8) | green | green |
| Seeded faults detected | 21 / 21 | 17 / 17 | all |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |
| Phase 3 gate run time | 26 s | 21 s | < 30 s |

## New decisions
- D-049 rooms carry cited required lux and maintenance factor; no standard table
- D-050 lumen method, UF interpolation, formula reference unconfirmed
- D-051 report as HTML + XLSX, no PDF dependency
- D-052 lightning option A with cited level values, geometry only

## Risks and open points
- Lumen-method reference not read in full (sources found were password-protected or blocked) -> owner names one.
- Lightning: rolling sphere and risk assessment (option B) not covered; level values must come from the engineer.
- Gate run time near the 30 s target; the phase 4 gate may need to share runs between items.

## Next
- 04 is in this push; then 06 phase 4 gate (gate script, seeds, phase 5 step files, phase-end report)
- Needed from the user: confirm option A, a lumen-method reference, required-illuminance and protection-level sources
