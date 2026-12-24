# ampergate progress report — 2026-12-24 — phase 2 phase-end

## Summary
Phase 2 is done except the real-project audit (05), deferred until the owner supplies an approved
project. Limits, demand rules and drawing templates are now data with cited sources; a Turkish
example runs end to end under the draft tr-interior profile and the draft BEDAŞ template. The gate
passed 17 items; no rule is verified by the owner yet (D-043: owner confirms at the end).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 03-distribution-templates | aec43a4 | ISO A sheets, title block from `document` data, BEDAŞ draft with EİTPHY Md. 11 fields |
| 06-phase2-gate | see STATUS | gate script in CI, Turkish example, phase 3 step files, this report |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 190 / green | 183 | green |
| CI on main | green | green | green |
| Golden cases (synthetic / real projects) | 2 examples + 12 seeded variants + title block / 0 | 1 + 12 / 0 | 1 real project |
| Limits in rule files (verified / total) | 0 / 12 tr-interior, 0 / 4 illustrative | 0 / 12 | all verified |
| Gate: two full passes, 43 output files + seeded eval | 8.8 s | 9.2 s (phase 1) | < 30 s |

## New decisions
- D-045: title block data in spec `document`; drawing templates as layout data; AG-TPL-001

## Risks and open points
- Every Turkish limit, demand rule and BEDAŞ field is unverified -> owner, docs/research/*.md.
- The Turkish example shows 32 voltage-drop errors: TR limits (1.5 %) against illustrative cables; expected.
- No real project compared yet -> owner supplies one; 05 runs then.
- BEDAŞ title block not public; EİTPHY 2003 may be superseded by later rules -> owner confirms.

## Next
- Phase 3: 01 site and compensation spec, 02 reactive power, 03 compensation diagram, 04 earth resistance, 05 earthing drawing, 06 gate
- Needed from the user: target power factor source and earthing formula source, or approval to gather them flagged (D-043 already allows); soil resistivity source; later an approved project
