# 02 — Turkish interior-installations profile

**Goal:** A `tr-interior` profile with limits cited from Turkish regulations, verified by the owner.

**To do**
- STOP AND ASK before writing values: the owner names the documents (e.g. the interior electrical installations regulation and its edition), the articles/tables, and who verifies (`verified: true` only after that person confirms). Regulation interpretation is the owner's decision.
- `rules/tr-interior/*.yaml`: one rule per limit with document, year, article; values typed in by the owner or copied by the owner's instruction from the cited article (no copyrighted tables committed; short limit values with citation only).
- Report header shows profile name and counts of verified/unverified rules.
- Tests: profile loads, each rule has a source, example checked against the profile.

**Done when:** check clean; owner confirmed the listed rules; pushed.

**Out of scope:** distribution-company templates (03).
