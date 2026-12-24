# 02 — Turkish interior-installations profile

**Goal:** A `tr-interior` profile with limits cited from Turkish regulations, verified by the owner.

**To do**
- (Changed by D-043: the agent gathers cited values itself, all `verified: false`; the owner confirms near the end.) Originally: stop and ask the owner for documents, articles and verifier.
- `rules/tr-interior/*.yaml`: one rule per limit with document, year, article; values typed in by the owner or copied by the owner's instruction from the cited article (no copyrighted tables committed; short limit values with citation only).
- Report header shows profile name and counts of verified/unverified rules.
- Tests: profile loads, each rule has a source, example checked against the profile.

**Done when:** check clean; owner confirmed the listed rules; pushed.

**Out of scope:** distribution-company templates (03).
