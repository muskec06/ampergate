# Phase 7 history

Older handoff notes.

### 01-own-dxf-roundtrip — done (fa17a47)
- What exists: ampergate/importer/dxf.py (`read_dxf`, `read_doc`, `ImportedSheet`, `round_trip_diff`, `expected_content`), XDATA ref on every DXF entity (render/dxf.py `APPID`), CLI `import-dxf`; tests/test_import_dxf.py (all sheets of both examples, en+tr)
- Next step will use: `read_doc` output for third-party DXF; extraction rules as data
- Run: uv run ampergate import-dxf out/riser.en.dxf --out out/riser.import.json
- Decision: D-061 (flat ImportedSheet, not AGD); DXF golden hashes updated for the XDATA
