# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-0/01-spec-schema](steps/phase-0/01-spec-schema.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** none
**Finished phases:** none

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 6 | active |
| 1 | Riser diagram | 6 | pending |
| 2 | Rule profile TR | 5 | pending |
| 3 | Modular panel | 6 | pending |
| 4 | Agent interface | 5 | pending |
| 5 | Import and audit | 5 | pending |
| 6 | Main panel | 5 | pending |

## Phase 0 — Foundation

| Step | State | Commit |
| --- | --- | --- |
| [01-spec-schema](steps/phase-0/01-spec-schema.md) | pending | |
| [02-calc-core](steps/phase-0/02-calc-core.md) | pending | |
| [03-findings-i18n](steps/phase-0/03-findings-i18n.md) | pending | |
| [04-agd-format](steps/phase-0/04-agd-format.md) | pending | |
| [05-svg-renderer](steps/phase-0/05-svg-renderer.md) | pending | |
| [06-phase0-gate](steps/phase-0/06-phase0-gate.md) | pending | |

## Open items

- Owner to supply: one approved real project (riser diagram, load schedule, voltage-drop table) as a reference case; needed by phase 1 gate.
- Owner to name: who confirms regulation limits (`verified` flag) and which distribution company's templates come first; needed by phase 2.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none

## Handoff notes (last 3)

### 00-skeleton — done (planning session)
- What exists: pyproject.toml (uv, hatchling), ampergate/cli.py (typer app: `--version`, `validate` stub), tests/test_cli.py, scripts/setup.sh, scripts/check.sh, scripts/progress.py, .github/workflows/ci.yml
- Next step will use: `ampergate.cli.app` (add real `validate`), package root `ampergate/`
- Run: bash scripts/setup.sh && bash scripts/check.sh
- Decision: D-001 to D-017 (D-013 to D-017 from the plan review: templates, data packs, text boxes, dev-tool licenses, early audit)
- Open/problem: see "Open items"
