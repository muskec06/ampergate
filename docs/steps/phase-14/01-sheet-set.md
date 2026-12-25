# 01 — Sheet set: collection, numbering, cover and register

**Goal:** One command gathers every drawing the spec supports into a numbered set with a cover sheet that lists the sheets.

**To do**
- `collect_sheets(spec, calc)`: fixed order (riser, table pages, compensation, earthing, lightning, panel fronts, main panel, generator, substation, weak current, plumbing), each drawing with a stable key.
- Numbering: the title block sheet field becomes `N / M` over the whole set (cover is sheet 1); drawing number prefix from the spec (`document.drawing_prefix`, default `E`).
- Cover sheet AGD: project and document fields, register table (no, drawing number, title).
- CLI `project-set` writes the numbered AGD, SVG and DXF files plus `set.json` (sheet no, key, file, title key).

**Done when:** example set written; describe clean on cover; check clean; pushed.

**Out of scope:** PDF (step 02), sheet revision tables.
