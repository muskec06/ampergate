# ampergate progress report — 2026-12-15 — phase 1 phase-end

## Summary
Phase 1 is done. The example spec now produces the riser diagram, the load schedule and the
voltage-drop table as AGD, SVG, DXF and XLSX in English and Turkish, byte-identical across runs.
The phase gate passed 25 checks; the reference-project item is "synthetic only" because no
approved project was supplied. All table data and limits are illustrative and unverified.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 05-dxf-renderer | f8c57ad | DXF with layers, blocks, Turkish text and the spec as payload |
| 06-tables | c273d07 | load schedule and voltage-drop tables, paged AGD + XLSX |
| 07-phase1-gate | see STATUS | gate script in CI, phase 2 step files, this report |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 147 / green | 134 | green |
| CI on main | green (d91d804) | green | green |
| Golden cases (synthetic / real projects) | 1 example (calc, findings, riser, 2 table kinds, DXF/XLSX hashes) / 0 | 1 / 0 | 1 real project in phase 2 |
| Limits in rule files (verified / total) | 0 / 0 (example: 4 illustrative limits + 1 illustrative rule ref) | 0 / 0 | all verified |
| Gate: two full passes, 44 output files | 9.2 s | — | < 30 s |

## New decisions
- D-037 DXF layers and spec payload; D-038 tables layout and XLSX; D-039 fixed DXF class order

## Risks and open points
- No real project compared: formulas and selections are tested only against hand cases.
- Ampacities, limits and the voltage-drop formula source still unconfirmed by the owner.
- Phase 2 steps 02 (TR limits), 03 (distribution-company template) and 05 (real audit) need owner input.

## Next
- Phase 2: 01 rule engine (no owner input needed), then 02–06
- Needed from the user: who verifies limits and which documents/articles; first distribution
  company and its template; one approved real project for the audit
