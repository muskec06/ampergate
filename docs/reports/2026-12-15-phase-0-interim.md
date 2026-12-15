# ampergate progress report — 2026-12-15 — phase 0 interim

## Summary
Steps 01–04 of phase 0 are done: a validated spec with templates, the calc core (installed and
demand power, currents, phase balancing), findings with en/tr summaries, and the AGD drawing
format with `describe`. Everything runs from one example; no regulation value is in code.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-spec-schema | 35623a2 | Spec model, template expansion with stable ids, `validate`, docs/spec.md |
| 02-calc-core | 1a6707f | Loads, demand factor from the spec, currents, greedy phase balance, calc.json golden |
| 03-findings-i18n | a2f386d | Finding/Report, findings.json and summary.txt, en/tr strings, two structural checks |
| 04-agd-format | see STATUS | AGD model, symbol set, deterministic IO, text width estimate, `describe` |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 86 / green | 3 | green |
| CI on main | green (last checked after 03) | - | green |
| Golden cases (synthetic / real projects) | 1 example (calc, findings, 2 summaries) + 1 AGD sample / 0 | 0 / 0 | real project by phase 1 gate |
| Limits in rule files (verified / total) | 0 / 0 (1 illustrative limit in the example spec) | 0 / 0 | all verified |
| Full pipeline run time on the example | 0.2 s (`check`) | - | < 5 s |

## New decisions
- D-022 ids and instance feeder override; D-023 Literal enums, power factor required
- D-024 demand model; D-025 phase voltage, phase count, balancing, imbalance definition
- D-026 findings language-independent, spec hash, spec `limits`; D-027 pydantic messages English
- D-028 AGD coordinates/roles/embedded symbols; D-029 text width factors

## Risks and open points
- Imbalance definition (max deviation from mean) and demand model (factor x subtree installed) are
  modelling choices; the owner should confirm they match local practice -> owner, before phase 2.
- Phase voltage is U/sqrt(3) (230.94 V at 400 V), not a nominal 230 V -> owner to confirm.
- Owner data still needed: reference project, cable ampacity sample values (see STATUS open items).

## Next
- 05-svg-renderer, 06-phase0-gate (writes phase 1 step files)
- Needed from the user: confirmation of the two modelling choices above; open items in STATUS.
