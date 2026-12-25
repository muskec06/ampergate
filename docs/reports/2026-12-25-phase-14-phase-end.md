# ampergate progress report — 2026-12-25 — phase 14 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 14 (project document set) is done; the phase 14 gate passes (9 items, ~5 s). One command,
`project-set`, gathers every drawing the spec supports, numbers it over the set (E-NN / total),
puts a cover with the sheet register first and writes one PDF per language with bookmarks plus a
manifest with sha256 hashes. The PDF renderer is in-house (stdlib only, base-14 fonts).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 14/01 sheet-set | 9ae51e1 | Set order, numbering in the title block, cover with register. |
| 14/02 pdf-renderer | 3cbf8a0 | AGD -> PDF with Turkish letters and Symbol glyphs, no dependency. |
| 14/03 set-pdf | 06e53c1 | One set PDF per language with bookmarks; hashed set.json. |
| 14/04 phase14-gate | see STATUS | Gate over numbering, determinism, PDF structure, hashes. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 328 / green | 320 | green |
| CI on main | green to 13/04; phase 14 pushes run in CI | green | green |
| Gates PASS | phases 0-14 | 0-13 | all |
| Seeded faults detected | 33 / 33 | 33 / 33 | all |
| Example sets | apartment 46 sheets (~390 kB PDF), office 17 | - | - |

## New decisions
- D-091 phase 14 scope; D-092 set order and numbering; D-093 PDF renderer; D-094 set PDF.

## Open owner items (full list in STATUS "Open items")
- Set order, contents and numbering format against the distribution company.
- Earlier: plumbing pack, transformer limit, weak-current minimums, regulation limits (D-043).

## Next
- Owner names a new phase (ideas: quantity take-off and cost, PV, cable tray) or supplies data.
