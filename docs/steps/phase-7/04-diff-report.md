# 04 — Drawing-vs-calculation diff report

**Goal:** Compare what a drawing states (cable, breaker, power, voltage drop) with what ampergate calculates from the confirmed spec.

**To do**
- Diff per element id: stated value, calculated value, difference, and the rule and limit when a finding applies.
- `ampergate audit <dxf> --spec <confirmed spec>` writing a table (AGD, XLSX, HTML) through the existing renderers.
- Wording: differences and calculated values against cited limits only; no verdict on the design.

**Done when:** fixture with seeded differences reports each one; check clean; pushed.

**Out of scope:** changing the drawing; automatic fixes.
