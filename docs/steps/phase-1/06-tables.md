# 06 — Load schedule and voltage-drop tables

**Goal:** Load schedule (yükleme cetveli) and voltage-drop table as AGD tables (to SVG/DXF) and as XLSX.

**To do**
- `ampergate/layout/tables.py`: columns as data (i18n header keys, units, number formats); rows from calc results; long tables split into sheets with repeated headers.
- Add openpyxl (MIT); `ampergate/render/xlsx.py`: one workbook, one sheet per table, headers from i18n, numbers as numbers with fixed formats, source/verified notes in a footer row.
- Unverified limits and illustrative data packs are shown in the table notes.
- `ampergate tables <spec> --lang --out out/` writes AGD, SVG, DXF and XLSX.
- Tests: golden AGD tables; XLSX read back with openpyxl (values, headers in both languages); deterministic workbook (fixed document properties).

**Done when:** check clean; example tables generated in all formats; pushed.

**Out of scope:** rule profiles, panel layouts.
