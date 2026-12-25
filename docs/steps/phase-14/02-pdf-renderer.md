# 02 — AGD -> PDF renderer

**Goal:** A dependency-free PDF renderer next to SVG and DXF: one AGD sheet -> one PDF page in mm.

**To do**
- `ampergate/render/pdf.py`: lines, polylines, rects, circles, arcs (Bezier), symbols, text, tables; base-14 Helvetica with a custom encoding covering Turkish letters; text squeezed horizontally (Tz) when the width estimate exceeds its box, like SVG.
- Deterministic bytes (no dates, fixed ids); CLI `render --pdf`.
- Tests: structure (xref offsets valid), determinism, Turkish glyphs encoded.

**Done when:** example sheets render; check clean; pushed.

**Out of scope:** font embedding, PDF/A.
