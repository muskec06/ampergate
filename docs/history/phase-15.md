# Phase 15 — older handoff notes

### 01-levels-and-roles — done (6e34385)
- What exists: spec `Building`/`Level`, `Panel.level` (expand `_levels`); AGD roles zone, grid, bus, node, heading, note; RoleStyle fill/dash/text/bold in style.yaml; bold PDF font
- Next step will use: roles in layout code, `spec.building.levels`
- Run: uv run ampergate validate examples/apartment-block.yaml
- Decision: D-098, D-099

### 02-riser-by-storeys — done (6e34385)
- What exists: layout/riser.py (new `layout_riser`, `_arrange` for side/column/row, lanes), layout/riser.yaml, layout/legend.py (`legend(names, notes, x, top, height)`), tests/test_riser.py (`hard_case`, wire/text/symbol overlap checks)
- Next step will use: `legend`, the strip beside the title block, roles heading and note
- Run: uv run ampergate riser examples/apartment-block.yaml --out out/
- Decision: D-100
- Open: very many feeders make a wide busbar (14 mm per lane); owner's sample riser drawing still wanted

### 03-title-block-cover — done (29392b1)
- What exists: layout/template.py (`title_block`, `block_height(spec, tpl, all_revisions)`, `sheet_number_box`), title block sizes in templates/*.yaml, spec `Revision`/`Document.revisions`, layout/sheetset.py `_cover` (register columns, project and installation data)
- Next step will use: `block_height(spec, tpl)`, `legend`, storey bands of layout/riser.py
- Run: uv run ampergate project-set examples/apartment-block.yaml --out out/set
- Decision: D-101
- Open: owner's BEDAŞ title block sample; table pages still leave A2 half empty (moved into step 05)

### 04a-tree-risers — done (4928e6b)
- What exists: layout/parts.py (`Canvas`, `Label`, `key_label`, `literal_label`, `storey_bands`, `finish`), layout/tree_riser.py (`tree_sheet(spec, head, entries, notes, name)`), wc-*/pl-* symbols, tests/drawing_checks.py
- Next step will use: `Canvas`, `finish`, `legend(names, notes, ...)`, `check_overlaps`, `check_wires`, `check_inside`
- Run: uv run ampergate weak-current examples/apartment-block.yaml --out out/
- Decision: D-102
- Open: plumbing spaces carry panel names (the model hangs fixtures on panels)
