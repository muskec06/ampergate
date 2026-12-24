# ampergate progress report — 2026-12-24 — phase 3 interim

## Summary
Four of six phase 3 steps are done: spec sections for site, earthing and compensation; reactive
power with capacitor step selection; the compensation panel diagram; earth resistance per
electrode. Formulas come from an EMO paper (compensation) and the earthing regulation's Ek-K, both
cited and unverified. No Turkish earth-resistance limit for a consumer installation was found.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-site-compensation-spec | e8d21b4 | `site` (soil resistivity), `earthing` (electrodes), `compensation` sections |
| 02-reactive-power | 3dc97ee | Q = P(tan φ1 − tan φ2), smallest step set, reactive ratio rule 33 % / 20 % |
| 03-compensation-diagram | 34ed2ff | single-line diagram: breaker, relay, steps with contactor and capacitor |
| 04-earth-resistance | see STATUS | ETTY Ek-K rod/strip/ring/mesh formulas; bounds for several electrodes |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 203 / green | 190 | green |
| CI on main | green (last checked 34ed2ff) | green | green |
| Golden cases (synthetic / real projects) | 2 examples + 12 seeded + title block + compensation diagram / 0 | same minus diagram / 0 | 1 real project |
| Limits in rule files (verified / total) | 0 / 14 tr-interior, 0 / 4 illustrative | 0 / 12 | all verified |
| Full pipeline run time on the example | gate 9.4 s for two passes | 8.9 s | < 30 s |

## New decisions
- D-046 spec sections; D-047 compensation method and reactive ratio check; D-048 earth resistance bounds

## Risks and open points
- Reactive limits come from a paper quoting a repealed EPDK regulation -> owner confirms the current article.
- Earthing: foundation treated with the mesh formula, strip "d" definition, no combination method,
  no limit for TN consumer installations -> owner (docs/research/limits-tr-eu.md).
- Capacitor steps and soil resistivity in the examples are invented.

## Next
- 05 earthing drawing and table, 06 phase gate
- Needed from the user: earth-resistance limit source (or distribution company value); current EPDK reactive article; a soil measurement report format if available
