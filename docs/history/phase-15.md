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

## Phase 15 — drawing quality

| Step | State | Commit |
| --- | --- | --- |
| [01-levels-and-roles](steps/phase-15/01-levels-and-roles.md) | done | 6e34385 |
| [02-riser-by-storeys](steps/phase-15/02-riser-by-storeys.md) | done | 6e34385 |
| [03-title-block-cover](steps/phase-15/03-title-block-cover.md) | done | 29392b1 |
| [04a-tree-risers](steps/phase-15/04a-tree-risers.md) | done | 4928e6b |
| [04b-single-line](steps/phase-15/04b-single-line.md) | done | 43408a9 |
| [05a-panel-fronts](steps/phase-15/05a-panel-fronts.md) | done | fa2336c |
| [05b-tables-and-plan](steps/phase-15/05b-tables-and-plan.md) | done | a5e6466 |
| [06-phase15-gate](steps/phase-15/06-phase15-gate.md) | done | (see note) |

### 04b-single-line — done (43408a9)
- What exists: layout/single_line.py (`plan`, `centres`, `bus`, `under`), single_line.yaml, new substation_sld, generator_sld, compensation, earthing layouts; symbols transformer, generator, network, ats, mv-*, earth-*; tests/test_single_line.py
- Next step will use: `Canvas`, `finish`, `plan` for panel fronts; `block_height(spec, tpl)` in tables
- Run: uv run ampergate substation-diagram examples/substation-office.yaml --out out/
- Decision: D-103
- Open: the lightning roof plan, panel fronts and tables still have the old look (step 05)
