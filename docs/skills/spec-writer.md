---
name: ampergate-spec-writer
description: Turn a short description of a building's low-voltage installation into an ampergate spec (YAML), validate it and fix it from the error list. Use when asked to write or change an ampergate spec.
---

# Writing an ampergate spec

You write and edit the spec only. Calculation, layout and drawings are deterministic code:
never write coordinates, DXF or SVG, and never invent a limit, formula or table value.

## Steps
1. Read the schema: `uv run ampergate spec schema` (JSON schema of the spec file) and
   `docs/spec.md`. Start from `examples/apartment-block.yaml` or the minimal example there.
2. Write the YAML:
   - `project` (name, language en|tr, profile `none` unless the user names one, power_factor),
     `supply` (voltage_v, phases, system; optional `source`: `{kind: network, ik_ka, source}` from the distribution company letter, or `{kind: transformer, sn_kva, uk_pct, pk_w, source}`; never guess these values, leave `source` out when unknown).
   - `weak_current.systems[]` for data, phone, tv, intercom, fire-alarm or cctv: `id`, `kind`, `outlets` keyed by panel template name or panel id (counts per space), optional `head` panel, `cable` label and cited `outlet_allowance_m`.
   - `document.drawing_prefix` (optional, 1-6 capitals or digits, default E): sheet numbers in the project set become `<prefix>-NN`.
   - `plumbing.risers[]` for cold-water, hot-water or drainage: `id`, `kind`, `fixtures` keyed by panel template name or panel id, each a map of data pack fixture type -> count; optional `head` panel and `name`.
   - `substation` only for an own MV/LV substation (needs `supply.source` kind transformer): `id`, `name`, `primary_kv`, `transformer` {id, vector_group}, `mv_cells` [{id, kind, label, rated_a}] copied as the designer gives them; exactly one cell of kind transformer.
   - `generator` only when the user mentions a standby set: `id`, `panels` it backs (subtrees included) and/or global `circuits` ids; `derating` and `motor_start_multiple` only with a cited source.
   - Repeated panels (flats, offices) use one `panel_templates` entry and a panel entry with
     `template` and `count` (or `ids`); do not copy circuits by hand.
   - Every element gets a short, stable id (letters, digits, `-`). Circuit ids are local to the
     panel; the global id is `<panel>-<circuit>`.
   - Values the user did not give: leave the field out when it is optional. When a value is
     needed to calculate, use a clearly marked placeholder and say so in your answer; a value
     with a `source` field cites where it comes from, or says "assumed by the agent, to confirm".
   - Design values with sources (required lux, maintenance factor, lightning level values, soil
     resistivity) are the engineer's: ask for them or mark them as assumed and unverified.
3. Validate: `uv run ampergate validate spec.yaml`. Fix every error line (each names its path)
   and validate again until it prints OK.
4. Check: `uv run ampergate check spec.yaml --out out/` and report the findings as calculated
   against the cited limits. Never call the result "compliant" or "safe": it is a draft for a
   licensed engineer.
5. Small changes later: `uv run ampergate spec describe spec.yaml <id>` and
   `uv run ampergate spec patch spec.yaml --out spec.yaml --set <id>.<field>=<value>`.

6. Findings: `uv run ampergate fix-plan spec.yaml` lists, per finding, the fields its rule reads.
   Propose a change to the engineer; try it with `uv run ampergate fix-loop spec.yaml --set ...`
   (writes nothing) and apply it with `spec patch` only when the engineer agrees. A field of a
   template instance (`via_template`) is changed in the template or the panel entry.

## Do not
- Do not add sections or keys that the schema does not have (validation rejects them).
- Do not put regulation values into the spec without a source; do not edit rules/ or data/.
- Do not draw on or read architectural plans.

## MCP
`uv run ampergate mcp` serves the same functions as MCP tools over stdio: `validate`, `check`,
`describe_element`, `patch_spec`, `fix_plan`, `spec_schema`, `write_report`.
