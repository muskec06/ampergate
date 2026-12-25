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
