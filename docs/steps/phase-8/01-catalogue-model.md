# 01 — Vendor catalogue data model

**Goal:** A data-pack section for vendor devices (MCCB, MCB, busbar systems, enclosures) with dimensions, ratings and losses, each row with its source and licence.

**To do**
- STOP AND ASK first: which vendors, where the data comes from and whether its licence allows redistribution (data/README.md). Without an answer, only an illustrative pack with made-up values.
- Pack schema: device id, kind, rated current, poles, width/height/depth mm, power loss W per pole at rated current, source, verified.
- Validation and `ampergate data show` for the new section.

**Done when:** schema and illustrative rows validate; tests; check clean; pushed.

**Out of scope:** real vendor data without the owner's licence decision; selection logic (02).
