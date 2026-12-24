# 02 — DXF text and block extraction into AGD

**Goal:** Extract texts, block references with attributes and polylines from a third-party DXF riser diagram into an AGD with source coordinates.

**To do**
- Extraction rules as data (layer and block name patterns, attribute names), not code.
- Synthetic third-party-style DXF fixtures written by test code (never copied drawings).
- `ampergate describe` on the extracted AGD; counts of texts, blocks and unknown items.

**Done when:** fixtures extract with expected counts; unknown items reported, never dropped silently; check clean; pushed.

**Out of scope:** DWG; floor-plan drawings; any check on imported content (03 confirms first).
