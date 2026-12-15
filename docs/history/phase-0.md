# Phase 0 history

Older handoff notes.

### 00-skeleton — done (planning session)
- What exists: pyproject.toml (uv, hatchling), ampergate/cli.py (typer app: `--version`, `validate` stub), tests/test_cli.py, scripts/setup.sh, scripts/check.sh, scripts/progress.py, .github/workflows/ci.yml
- Next step will use: `ampergate.cli.app` (add real `validate`), package root `ampergate/`
- Run: bash scripts/setup.sh && bash scripts/check.sh
- Decision: D-001 to D-020 (D-013 to D-020 from plan reviews: templates, data packs, text boxes, dev-tool licenses, early audit, calculation set in scope, drawings as core output)
- Open/problem: see "Open items"

### 01-spec-schema — done (35623a2)
- What exists: ampergate/spec/model.py (SpecFile input, Spec/Panel/Circuit expanded), spec/expand.py (`expand`, `SpecError.lines`), spec/load.py (`load_spec`, `parse_spec`), examples/apartment-block.yaml (13 panels, 75 circuits), docs/spec.md
- Next step will use: `load_spec(path) -> Spec`; `spec.panels`, `spec.circuits`, `spec.panel(id)`; Circuit.power_w or count*unit_power_w; pf = circuit.power_factor or project.power_factor
- Run: uv run ampergate validate examples/apartment-block.yaml
- Decision: D-022 (ids, instance feeder override), D-023 (Literal enums, power_factor required)
- Open/problem: CLI "ok: ..." line and validation messages are English literals; step 03 routes them through i18n
