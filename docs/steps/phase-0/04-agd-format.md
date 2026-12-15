# 04 — AGD format

**Goal:** The drawing format defined, validated and inspectable. Read docs/PROJECT.md section 5 first (grep "AGD").

**To do**
- `ampergate/drawing/model.py` (pydantic): Drawing (format version, spec hash, sheet: width, height, title-block fields), symbol table, items: line, polyline, rect, circle, arc, text, symbol, table. Every item: `ref`, `role`; no colours, layers or fonts.
- Text item: i18n key + args, or literal; anchor, height and reserved box width in mm. `ampergate/drawing/textwidth.py`: own width estimate (per-character class factors x height), used later by layout; the longer of en/tr decides the box.
- One sheet per file with free width and height.
- `ampergate/drawing/io.py`: write with sorted keys, 0.01 mm rounding, fixed item order (by role, then ref, then position); read back equals the original.
- A first symbol set as data (`ampergate/drawing/symbols.yaml`): breaker, residual-current device, meter, panel box, earth, load arrow; drawn by us from basic shapes, not copied from any library.
- `ampergate describe <file.agd.json>`: at most 40 lines: sheet, counts by role and by symbol, bounding box, refs not found in a given spec (`--spec`).
- docs/agd.md: the format in at most 80 lines with one tiny example.
- A hand-built sample drawing in tests (one panel, two circuits) to exercise the format.
- Tests: round trip, determinism, validation errors, describe output.

**Done when:** check clean; sample AGD round-trips byte-identical; pushed.

**Out of scope:** layout from a spec (phase 1), SVG and DXF output.
