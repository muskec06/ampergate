# 04 — Riser layout

**Goal:** Riser diagram (kolon şeması) as AGD from the spec and calc results.

**To do**
- `ampergate/layout/riser.py`: `layout_riser(spec, calc, lang_boxes) -> Drawing`; panel tree top-down: main panel, feeders with meter, breaker and cable labels, sub-panels by floor; repeated template instances drawn once per instance with stable refs.
- Grid rules as data (spacing, text heights) in `ampergate/layout/riser.yaml`; text boxes from `box_width` (widest of en/tr).
- Title block fields: project name, drawing title key, spec hash, "draft for review" note key.
- No overlaps: test that item boxes of different refs (except wires) do not intersect; everything inside the sheet; sheet grows with the tree.
- `ampergate riser <spec> --out out/` writes riser.agd.json and SVG previews; `describe` shows no refs missing from the spec.
- Golden AGD for the example; one preview looked at and described in the handoff note.

**Done when:** check clean; golden riser AGD and SVGs committed; pushed.

**Out of scope:** DXF (05), tables (06), floor plans.
