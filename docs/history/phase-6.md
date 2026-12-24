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

### 02-nl-to-spec-skill — done (d9fb680)
- What exists: docs/skills/spec-writer.md (skill), CLI `spec schema`, eval/nl/cases.yaml + ref/*.yaml, scripts/eval_nl.py (`check`), tests/test_nl.py
- Next step will use: CLI functions for MCP tools (03, needs dependency approval); findings + `apply_edits` for the fix loop (04)
- Run: uv run python scripts/eval_nl.py
- Decision: D-058

## Phase 6 — Agent interface

| Step | State | Commit |
| --- | --- | --- |
| [01-describe-patch](steps/phase-6/01-describe-patch.md) | done | e47a063 |
| [02-nl-to-spec-skill](steps/phase-6/02-nl-to-spec-skill.md) | done | d9fb680 |
| [03-mcp-server](steps/phase-6/03-mcp-server.md) | done | 153d343 |
| [04-fix-loop](steps/phase-6/04-fix-loop.md) | done | aec83cd |
| [05-phase6-gate](steps/phase-6/05-phase6-gate.md) | done | 54d8d89 |
| deferred: [phase-2/05-first-audit](steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

### 03-mcp-server — done (153d343)
- What exists: ampergate/mcp_server.py (`handle`, `serve`, `TOOLS`), CLI `ampergate mcp`; tests/test_mcp.py (protocol, every tool, subprocess)
- Next step will use: `run_checks` findings, `apply_edits`, eval/seeded patches for the fix loop
- Run: printf '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n' | uv run ampergate mcp
- Decision: D-059 (no SDK dependency)

### 04-fix-loop — done (aec83cd)
- What exists: rules/fix-hints.yaml, ampergate/evaluate/fix.py (`fix_plan`, `fix_loop`, `load_hints`, `element_kind`), CLI `fix-plan`, `fix-loop`, MCP tool `fix_plan`; tests/test_fix.py (7 seeded faults fixed and re-checked)
- Next step will use: gate script over spec describe/patch, eval_nl, MCP, fix loop
- Run: uv run ampergate fix-plan examples/apartment-block.yaml
- Decision: D-060; interim report docs/reports/2026-12-24-phase6-interim.md

### 05-phase6-gate — done (54d8d89)
- What exists: scripts/gate_phase6.py (13 items, ~5 s, CI) -> evals/phase6_gate.json; eval/fix/fixes.yaml (`load_fixes`, `seeded_data`); docs/steps/phase-7/01..05
- Next step will use: ezdxf reading in ampergate/importer/dxf.py; AGD model (ampergate/drawing) as the import target
- Run: uv run python scripts/gate_phase6.py --no-ci-check
- Decision: none new; phase 7 DWG reading needs a converter -> stop and ask about its licence
