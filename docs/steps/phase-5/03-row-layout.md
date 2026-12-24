# 03 — Row layout rules

**Goal:** Place devices on rows deterministically.

**To do**
- Rules as data (rules/*.yaml or a layout YAML): main device first, RCD groups with their circuits, phase order, spare at row ends, no group split across rows when it fits.
- Layout code produces row/slot assignments with stable element ids; tests for each rule.

**Done when:** check clean; rule tests pass; pushed.

**Out of scope:** drawing (04).
