# 02 — Natural language to spec skill

**Goal:** A documented agent skill that turns a short description into a valid spec.

**To do**
- Skill file (instructions only, no code that writes coordinates) with the spec schema summary, the example specs and the rule "validate, then fix from the error list".
- `ampergate spec schema` prints the JSON schema of the spec for agents.
- Eval: a handful of written descriptions with expected element counts; scripted check that the produced specs validate (run by a person or CI with a model only if the owner approves cost).

**Done when:** check clean; schema command tested; skill documented; pushed.

**Out of scope:** an LLM call inside the package (scope guard).
