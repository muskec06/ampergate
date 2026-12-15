# 05 — DXF renderer

**Goal:** AGD drawn as DXF for delivery, with layers per role and Turkish text.

**To do**
- Add ezdxf (MIT) as runtime dependency; `ampergate/render/dxf.py`: `render_dxf(drawing, lang, style) -> bytes`.
- Layers from a style map (role -> layer name, colour, lineweight) as data; symbols as blocks with inserts; text as TEXT/MTEXT fitted to the reserved box (width factor), UTF-8 with Turkish characters.
- Embed the source spec (and its hash) in the DXF (e.g. XDATA or a dictionary) so own DXF files import back in phase 7.
- Deterministic output: fixed handles/seed and header timestamps; same AGD gives identical bytes (or document the fields that cannot be fixed and compare without them).
- Tests: ezdxf audit passes; read back counts entities per layer and the spec payload; Turkish text round trip.
- `ampergate render --format dxf`.

**Done when:** check clean; riser DXF for the example passes audit and reads back; pushed.

**Out of scope:** DWG, PDF, import.
