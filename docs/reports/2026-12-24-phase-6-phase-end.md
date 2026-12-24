# ampergate progress report — 2026-12-24 — phase 6 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 6 (agent interface) is done: agents read and change the spec by element id, write specs
with a skill, call every function as MCP tools, and get candidate fields per finding. The phase 6
gate passes (13 items, ~5 s). No model call in the package or CI; the engineer decides changes.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 6/05 phase6-gate | see STATUS | Gate over describe/patch, schema, NL eval, MCP, fix loop; phase 7 step files. |
| 6/01–6/04 | e47a063..aec83cd | See the phase 6 interim report. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 247 / green | 247 | green |
| CI on main | green to 6/04 (6/05 runs on push) | green | green |
| Golden cases (synthetic / real projects) | 1 / 0 | 1 / 0 | |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |
| Phase 6 gate run time | 4.7 s | - | < 30 s |
| Seeded findings with fix candidates | 20 / 20 | - | all |

## New decisions
- None since the interim report (D-057..D-060 are listed there).

## Risks and open points
- NL-to-spec is not measured against a live model (no model cost without owner approval) -> owner
  decides whether CI may call a model.
- Phase 7 reads third-party DXF only; DWG needs a converter whose licence must be checked -> owner.
- No approved real project yet: phase 2/05 first audit and phase 7 audit fixtures stay synthetic.

## Next
- Phase 7: own-DXF round trip, DXF extraction, draft spec with confidence flags, diff report, gate.
- Needed from the user: an approved real project (DXF and its tables) when available; a decision
  on DWG support (converter and licence) before it is needed; regulation confirmations (D-043).
