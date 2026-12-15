# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-0/02-calc-core](steps/phase-0/02-calc-core.md)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** none
**Finished phases:** none

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 6 | active |
| 1 | Riser diagram | 7 | pending |
| 2 | Rule profile TR | 6 | pending |
| 3 | Compensation and earthing | 6 | pending |
| 4 | Lighting and lightning protection | 6 | pending |
| 5 | Modular panel | 6 | pending |
| 6 | Agent interface | 5 | pending |
| 7 | Import and audit | 5 | pending |
| 8 | Main panel | 5 | pending |

## Phase 0 — Foundation

| Step | State | Commit |
| --- | --- | --- |
| [01-spec-schema](steps/phase-0/01-spec-schema.md) | done | (see note) |
| [02-calc-core](steps/phase-0/02-calc-core.md) | pending | |
| [03-findings-i18n](steps/phase-0/03-findings-i18n.md) | pending | |
| [04-agd-format](steps/phase-0/04-agd-format.md) | pending | |
| [05-svg-renderer](steps/phase-0/05-svg-renderer.md) | pending | |
| [06-phase0-gate](steps/phase-0/06-phase0-gate.md) | pending | |

## Open items

- Owner to supply: one approved real project (riser diagram, load schedule, voltage-drop table) as a reference case; needed by phase 1 gate.
- Owner to supply: sample cable ampacity values with their source (catalogue or document name); needed by phase 1 step 01.
- Owner to decide: lightning-protection method and lighting input data source; needed by phase 4.
- Owner to name: who confirms regulation limits (`verified` flag) and which distribution company's templates come first; needed by phase 2.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none

## Handoff notes (last 3)

### 01-spec-schema — done (see git log)
- What exists: ampergate/spec/model.py (SpecFile input, Spec/Panel/Circuit expanded), spec/expand.py (`expand`, `SpecError.lines`), spec/load.py (`load_spec`, `parse_spec`), examples/apartment-block.yaml (13 panels, 75 circuits), docs/spec.md
- Next step will use: `load_spec(path) -> Spec`; `spec.panels`, `spec.circuits`, `spec.panel(id)`; Circuit.power_w or count*unit_power_w; pf = circuit.power_factor or project.power_factor
- Run: uv run ampergate validate examples/apartment-block.yaml
- Decision: D-022 (ids, instance feeder override), D-023 (Literal enums, power_factor required)
- Open/problem: CLI "ok: ..." line and validation messages are English literals; step 03 routes them through i18n

### 00-skeleton — done (planning session)
- What exists: pyproject.toml (uv, hatchling), ampergate/cli.py (typer app: `--version`, `validate` stub), tests/test_cli.py, scripts/setup.sh, scripts/check.sh, scripts/progress.py, .github/workflows/ci.yml
- Next step will use: `ampergate.cli.app` (add real `validate`), package root `ampergate/`
- Run: bash scripts/setup.sh && bash scripts/check.sh
- Decision: D-001 to D-020 (D-013 to D-020 from plan reviews: templates, data packs, text boxes, dev-tool licenses, early audit, calculation set in scope, drawings as core output)
- Open/problem: see "Open items"
