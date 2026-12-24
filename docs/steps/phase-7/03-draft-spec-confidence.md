# 03 — Assisted draft spec with confidence flags

**Goal:** Turn extracted AGD into a draft spec where every value carries where it came from and how sure the mapping is.

**To do**
- Draft spec writer: panels, circuits, powers, lengths, cable and breaker from extracted texts; a side file maps each value to its source item and a confidence (exact text, pattern, guessed).
- Guessed values are marked to confirm; `ampergate check` refuses an imported spec until the engineer confirms it (flag in the spec).
- Report of values that could not be mapped.

**Done when:** fixture DXF gives a draft spec that validates after confirmation; low-confidence values listed; check clean; pushed.

**Out of scope:** an LLM writing the spec from the drawing inside the package (agents may use the skill; the package stays deterministic).
