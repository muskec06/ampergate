# 02 — Cumulative units and riser pipe size

**Goal:** Units summed along the riser from each space back to the head; each segment gets the smallest pack pipe size whose max units covers its sum.

**To do**
- Segment = a panel on the paths (its own fixtures plus everything below it in the riser).
- AG-PL-001 (error): no pack pipe size covers a segment's units.
- Table `plumbing` (riser, segment, fixtures, units, DN); report sources and the pack's verified state.
- Seeded fault.

**Done when:** hand case; seed detected; check clean; pushed.

**Out of scope:** simultaneity formulas from standards (no cited source in the repo), velocities, pressure.
