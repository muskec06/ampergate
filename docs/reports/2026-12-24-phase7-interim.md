# ampergate progress report — 2026-12-24 — phase 7 interim

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 7 (import and audit) has its four working steps done: own DXF reads back with element ids,
third-party DXF texts and blocks are extracted by data rules, a draft spec records a source and
confidence per value and cannot be checked until confirmed, and `audit` lists drawing-vs-calculation
differences. All on synthetic fixtures; no real third-party drawing yet.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 7/01 own-dxf-roundtrip | fa17a47 | XDATA ids on DXF entities; importer; every sheet of both examples round-trips. |
| 7/02 dxf-extraction | 9cfbb78 | Regex/block rules in extract.yaml; unknown items listed, not dropped. |
| 7/03 draft-spec-confidence | 920bce6 | Draft spec + sources file; check refuses drafts (CLI and MCP). |
| 7/04 diff-report | see STATUS | Stated breaker/cable/voltage drop vs calculation per element. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 259 / green | 247 | green |
| CI on main | green to 7/02 | green | green |
| Golden cases (synthetic / real projects) | 1 / 0 | 1 / 0 | |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |
| Import fixtures (synthetic / real) | 1 / 0 | - | real ones from the owner |

## New decisions
- D-061: flat ImportedSheet, ids via XDATA. D-062: extraction rules as data.
- D-063: draft spec with per-value confidence; confirmation gate. D-064: audit compares own drop.

## Risks and open points
- Extraction rules are tuned to one synthetic fixture -> need the owner's real DXF drawings.
- Grouping by x columns assumes a vertical riser layout -> other layouts need other rules.
- Stated voltage drop: own or cumulative? -> owner confirms the drawing convention (D-064).
- DWG not supported (needs a converter; licence decision by the owner).

## Next
- 7/05 phase 7 gate, then phase 8 step files (main panel).
- Needed from the user: a few real riser DXF files (any office) to tune extraction; D-064 answer.
