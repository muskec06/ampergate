# 01 — Spec schema

**Goal:** A validated text spec of a building's LV installation and one example.

**To do**
- `ampergate/spec/model.py` (pydantic v2, strict): Project (name, language, profile), Supply (voltage, phases, system type), Panel (id, name, parent panel id, feeder: length m, cable optional, breaker optional), Circuit (id, panel id, kind: lighting | socket | fixed load | motor | spare, power W or count x unit power, phase optional, length m optional).
- Feeder also carries: meter (none | single-phase | three-phase, id), installation method (free text key for now). Panel may give `declared_power_w` instead of circuits (enough for a riser diagram); having both is an error.
- Templates: `panel_templates` (a panel with its circuits, written once) and panels that say `template: <name>` with `count` or an explicit id list; `expand(spec) -> Spec` produces concrete panels and circuits with stable ids (`<instance-id>-<circuit-id>`). The example uses one flat template for all flats.
- Project carries `power_factor` default and per-circuit override.
- Top-level section names `site`, `rooms`, `compensation`, `earthing`, `lightning` are reserved for phases 3 and 4: accepted when absent, rejected with "not supported yet" when present. Any other unknown key is an error.
- The panel tree has one root (main panel); ids are unique, lowercase, `[a-z0-9-]`; parents exist; no cycles.
- `ampergate/spec/load.py`: `load_spec(path) -> Spec`; errors name the element id and field, one line each.
- `examples/apartment-block.yaml`: a 5-floor, 10-flat block with main panel, floor/flat panels, common-area panel and lift; values are illustrative and marked so in a comment.
- CLI: `ampergate validate <spec.yaml>` prints `ok: N panels, M circuits` or the error lines; exit 0/2.
- docs/spec.md: the keys in one short table per element plus one minimal example (at most 80 lines); written as the reference an agent reads before authoring a spec.
- Tests: example loads; each validation error has a test; expansion is deterministic and ids are stable when a flat is added.

**Done when:** check clean; `uv run ampergate validate examples/apartment-block.yaml` prints ok; pushed.

**Out of scope:** any calculation, cable or breaker selection, drawing, rules.
