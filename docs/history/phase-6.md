# Phase 6 history

Older handoff notes.

### 06-phase5-gate — done (9174440)
- What exists: scripts/gate_phase5.py (14 items, in CI; describe in-process) -> evals/phase5_gate.json PASS; docs/steps/phase-6/01..05; phase 5 phase-end report
- Next step will use: spec load/expand, eval/seeded patch operations (ampergate/evaluate/seeded.py `apply_patch`), describe
- Run: uv run python scripts/gate_phase5.py --no-ci-check
- Decision: phase 6 step 03 stops and asks before adding the MCP SDK dependency

### 01-describe-patch — done (e47a063)
- What exists: ampergate/spec/edit.py (`locate`, `apply_edits`, `parse_set`, `Edit`, `EditError`, `element_calc`, `dump_yaml`), CLI `spec describe <spec> <id>` (JSON) and `spec patch <spec> --out F --set id.field=v --remove id`; tests/test_edit.py
- Next step will use: `ampergate spec describe/patch`, spec JSON schema from `SpecFile.model_json_schema()`
- Run: uv run ampergate spec describe examples/apartment-block.yaml common-l1
- Decision: D-057 (canonical YAML, comments lost; template instances refused)
