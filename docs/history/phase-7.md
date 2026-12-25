# Phase 7 history

Older handoff notes.

### 01-own-dxf-roundtrip — done (fa17a47)
- What exists: ampergate/importer/dxf.py (`read_dxf`, `read_doc`, `ImportedSheet`, `round_trip_diff`, `expected_content`), XDATA ref on every DXF entity (render/dxf.py `APPID`), CLI `import-dxf`; tests/test_import_dxf.py (all sheets of both examples, en+tr)
- Next step will use: `read_doc` output for third-party DXF; extraction rules as data
- Run: uv run ampergate import-dxf out/riser.en.dxf --out out/riser.import.json
- Decision: D-061 (flat ImportedSheet, not AGD); DXF golden hashes updated for the XDATA

### 02-dxf-extraction — done (9cfbb78)
- What exists: ampergate/importer/extract.py (`extract`, `match_text`, `load_rules`, `Extraction`, `Extracted`, `Match`) + extract.yaml; ImportedInsert.attribs; CLI `extract-dxf`; tests/test_extract.py (synthetic fixture built in the test)
- Next step will use: `Extraction.items` (kind, values, x/y, layer) to group values per circuit for a draft spec
- Run: uv run ampergate extract-dxf <file.dxf> --out out/x.json
- Decision: D-062; `describe` is not used on imports (no AGD, D-061): the extraction counts serve instead

## Phase 7 — Import and audit

| Step | State | Commit |
| --- | --- | --- |
| [01-own-dxf-roundtrip](steps/phase-7/01-own-dxf-roundtrip.md) | done | fa17a47 |
| [02-dxf-extraction](steps/phase-7/02-dxf-extraction.md) | done | 9cfbb78 |
| [03-draft-spec-confidence](steps/phase-7/03-draft-spec-confidence.md) | done | 920bce6 |
| [04-diff-report](steps/phase-7/04-diff-report.md) | done | 3701036 |
| [05-phase7-gate](steps/phase-7/05-phase7-gate.md) | done | 08c25ea |
| deferred: [phase-2/05-first-audit](steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

### 03-draft-spec-confidence — done (920bce6)
- What exists: ampergate/importer/draft.py (`build_draft`, `Draft`, `SourceEntry`, `Stated`), `Project.import_status`, `_require_confirmed` in CLI check and MCP check, CLI `draft-spec` (spec + .sources.json); tests/dxf_fixtures.py (`riser_dxf`), tests/test_draft.py
- Next step will use: `Draft.stated` (element, kind, values) vs calc selection/voltage_drop for the diff
- Run: uv run ampergate draft-spec <file.dxf> --out out/draft.yaml
- Decision: D-063

### 04-diff-report — done (3701036)
- What exists: ampergate/importer/diff.py (`audit`, `audit_table`, `DiffRow`, `QUANTITIES`), table `audit` in layout/tables.yaml, CLI `audit <dxf> --spec <confirmed>`; tests/test_audit.py
- Next step will use: tests/dxf_fixtures.py `riser_dxf`, `read_dxf`, `extract`, `build_draft`, `audit` for the gate
- Run: uv run ampergate audit drawing.dxf --spec confirmed.yaml --out out/
- Decision: D-064 (own drop compared; owner to confirm)

### 05-phase7-gate — done (08c25ea)
- What exists: scripts/gate_phase7.py (10 items, ~8 s, CI) -> evals/phase7_gate.json; docs/steps/phase-8/01..05
- Next step will use: data pack schema (ampergate/data/model.py, data/README.md) for a catalogue section
- Run: uv run python scripts/gate_phase7.py --no-ci-check
- Open: 8/01 needs the owner's vendor-data and licence decision before real data
