# 01 — Own-DXF round trip

**Goal:** Read back the DXF files ampergate writes and recover their AGD content (text, ids, layers), as the first import target.

**To do**
- ampergate/importer/dxf.py: read with ezdxf (already a runtime dependency); only ampergate/importer/ knows input formats.
- Map layers, texts and blocks of our own DXF back to AGD items; element ids from block attributes or text.
- `ampergate import-dxf <file> --out <agd>`; round trip test: spec -> DXF -> AGD equals the source AGD on ids and texts.

**Done when:** round trip test passes for riser, tables and panel fronts of both examples; check clean; pushed.

**Out of scope:** third-party DXF (02), DWG (needs a converter: stop and ask about its licence).
