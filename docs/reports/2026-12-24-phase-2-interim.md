# ampergate progress report — 2026-12-24 — phase 2 interim

## Summary
Four phase 2 steps are done: rule engine, seeded-fault evaluation, a Turkish interior-installations
profile and the regulation's demand factors. Under D-043 the agent gathered the Turkish limits
itself from the Elektrik İç Tesisleri Yönetmeliği (EMO-hosted copy; the official mevzuat.gov.tr text
was not reachable); all 12 rules are cited and unverified. Validation errors are now in Turkish too.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-rule-engine | 93390d5 | limits as profile data under rules/, merged with spec limits, origin per finding |
| 04-seeded-faults | 8780bc0 | 12 seeded faults, 12 detected, 0 false positives |
| 02-tr-profile | 7654c19 | tr-interior: voltage drop 1.5 % / 3 %, minimum sections, coordination, all unverified |
| 02b-tr-demand-factors | see STATUS | 8 kW 60 % / 40 % flat rule and building factor by number of flats |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 183 / green | 147 | green |
| CI on main | green | green | green |
| Golden cases (synthetic / real projects) | 1 example + 12 seeded variants / 0 | 1 / 0 | 1 real project |
| Limits in rule files (verified / total) | 0 / 12 (tr-interior) + 0 / 4 (illustrative) | 0 / 0 | all verified |
| Full pipeline run time on the example | under 1 s (`check`) | 0.26 s | < 5 s |

## New decisions
- D-040 rule profiles; D-041 seeded-fault format; D-042 translated validation errors
- D-043 agent gathers cited values, owner confirms at the end; D-044 demand rules as profile data

## Risks and open points
- The regulation text read is a 2004 consolidation; later amendments unchecked -> owner, official text.
- Interpretations (reference point = root panel, fixed loads at 1.5 %, demand band overlap, common loads) -> owner, 8 questions in docs/research/limits-tr-eu.md.
- The TR voltage-drop limits are far stricter than IEC's; with illustrative cables the example fails 26 times, which is expected, not tuned.
- Cable data is still invented -> manufacturer catalogue with permission.

## Next
- 03 distribution-company template fields (owner names the company), 05 first real audit, 06 gate
- Needed from the user: first distribution company; an approved project; official regulation PDF when convenient
