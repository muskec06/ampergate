# Phase 14 — Project document set (history)

### 01-sheet-set — done (9ae51e1)
- What exists: ampergate/layout/sheetset.py (`collect_sheets`, `build_set` -> list[SetSheet key/number/drawing], `_cover`, `_numbered`) + sheetset.yaml; spec `document.drawing_prefix`; CLI `project-set` (files <number>-<key>.*, set.json); goldens set.json, E-01-cover.agd.json
- Next step will use: `Drawing` items as rendered by render/svg.py (same text box and squeeze rules), `render.style.default_style()`
- Run: uv run ampergate project-set examples/apartment-block.yaml --out out/set
- Decision: D-091 (phase 14), D-092; apartment 46 sheets, office 17

## Phase 14 — Project document set

Chosen by the owner (D-091).

| Step | State | Commit |
| --- | --- | --- |
| [01-sheet-set](steps/phase-14/01-sheet-set.md) | done | 9ae51e1 |
| [02-pdf-renderer](steps/phase-14/02-pdf-renderer.md) | done | 3cbf8a0 |
| [03-set-pdf](steps/phase-14/03-set-pdf.md) | done | 06e53c1 |
| [04-phase14-gate](steps/phase-14/04-phase14-gate.md) | done | efb3256 |
| deferred: [phase-2/05-first-audit](steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

### 02-pdf-renderer — done (3cbf8a0)
- What exists: ampergate/render/pdf.py (`render_pdf(drawing, lang)`, `render_pdf_pages(pages, lang, outline)` multi-page with bookmarks already); CLI `render --format pdf`; tests/test_pdf.py (xref check, glyph encoding)
- Next step will use: `render_pdf_pages([s.drawing ...], lang, outline=[f"{s.number} {title}"])`, `build_set`
- Run: uv run ampergate render out/riser.agd.json --format pdf --lang tr
- Decision: D-093; checked visually with pdftoppm (dev only, not a dependency)

### 04-phase14-gate — done (efb3256)
- What exists: scripts/gate_phase14.py (9 items, ~5 s, CI) -> evals/phase14_gate.json; STATUS "After phase 14"; phase-14 phase-end report
- Next step will use: owner's new phase or real data for the open items
- Run: uv run python scripts/gate_phase14.py --no-ci-check
- Open: numbering format and set contents unconfirmed (D-092)

### 03-set-pdf — done (06e53c1)
- What exists: CLI `project-set` writes set.<lang>.pdf with bookmarks and set.json {project, spec_hash, pdf[{file, sha256}], sheets[{number, key, size_mm, files[{file, sha256}]}]}; tests in tests/test_sheetset.py
- Next step will use: `build_set`, `render_pdf_pages`, set.json
- Run: uv run ampergate project-set examples/apartment-block.yaml --out out/set
- Decision: D-094; apartment set PDF 46 pages (~390 kB), office 17

### review-fixes — done (5f1464a)
- What exists: embedded font in render/pdf.py (`missing_glyphs`), CLI `_clear_old_set`, rules `_without_pack`, tests/test_pack_gaps.py, seeds earth-single-above-limit and title-block-empty, docs/spec.md sections of phases 9-14
- Next step will use: owner data for the open items (first real project, cable catalogue)
- Run: uv run ampergate project-set examples/apartment-block.yaml --out out/set
- Decision: D-095 (replaces D-093), D-096, D-097
- Open: 6 rules have a unit test but no seeded fault (four need a gap in the pack)
