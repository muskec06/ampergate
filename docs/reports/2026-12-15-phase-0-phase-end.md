# ampergate progress report — 2026-12-15 — phase 0 phase end

## Summary
Phase 0 (foundation) is complete and its gate passed: spec -> calc -> findings -> AGD -> SVG runs
end to end on the example, byte-identical across runs, in English and Turkish. Since the interim
report the SVG renderer and the gate were added. All results are checked against a synthetic
example only; no real project and no regulation value exist yet.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 05-svg-renderer | 90e2fd6 | role styles as data, `render_svg` with symbols, i18n text fitted into boxes, preview script |
| 06-phase0-gate | see STATUS | gate script (17 items) in CI, phase 1 step files, this report |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 94 / green | 86 | green |
| CI on main | green (gate item "CI green on main" passed) | green | green |
| Golden cases (synthetic / real projects) | 1 example spec + 1 AGD sample (8 golden files) / 0 | 1 / 0 | real project by phase 1 gate |
| Limits in rule files (verified / total) | 0 / 0 (1 illustrative limit in the example spec) | 0 / 0 | all verified |
| Full pipeline run time on the example | 0.2 s (`check`); gate two passes 3.0 s | 0.2 s | < 5 s |

## New decisions
- D-030: preview via Playwright Chromium subprocess (dev-only, Apache-2.0 / BSD-3-Clause)
- D-031: SVG text placement and fitting; renderers sort items in AGD order

## Risks and open points
- Modelling choices D-024 (demand), D-025 (imbalance, phase voltage) await owner confirmation -> owner.
- Phase 1 needs owner inputs: cable ampacity sample values, voltage-drop formula source and limits,
  riser drawing conventions, DXF layer names -> owner; until then the illustrative pack is used and
  outputs say "illustrative"/"unverified".
- Text fitting uses an own width estimate; DXF/CAD fonts may still overflow boxes -> check in phase 1 step 05.

## Next
- Phase 1: 01 data packs, 02 cable and breaker selection, 03 voltage drop, 04 riser layout
- Needed from the user: the items under "Open items" in STATUS (none blocks step 01)
