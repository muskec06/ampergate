# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-2/02-tr-profile](steps/phase-2/02-tr-profile.md) (stop and ask the owner first)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-15 phase 1 phase-end](reports/2026-12-15-phase-1-phase-end.md)
**Finished phases:** 0, 1 (history: [phase-0](history/phase-0.md), [phase-1](history/phase-1.md))

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 6 | done |
| 1 | Riser diagram | 7 | done |
| 2 | Rule profile TR | 6 | active |
| 3 | Compensation and earthing | 6 | pending |
| 4 | Lighting and lightning protection | 6 | pending |
| 5 | Modular panel | 6 | pending |
| 6 | Agent interface | 5 | pending |
| 7 | Import and audit | 5 | pending |
| 8 | Main panel | 5 | pending |

## Phase 2 — Rule profile TR

| Step | State | Commit |
| --- | --- | --- |
| [01-rule-engine](steps/phase-2/01-rule-engine.md) | done | (see note) |
| [02-tr-profile](steps/phase-2/02-tr-profile.md) | pending | |
| [03-distribution-templates](steps/phase-2/03-distribution-templates.md) | pending | |
| [04-seeded-faults](steps/phase-2/04-seeded-faults.md) | pending | |
| [05-first-audit](steps/phase-2/05-first-audit.md) | pending | |
| [06-phase2-gate](steps/phase-2/06-phase2-gate.md) | pending | |

## Open items

- Owner to confirm (phase 0 modelling choices): demand = factor x subtree installed power (D-024); phase imbalance = max deviation from mean / mean (D-025); phase voltage = U/sqrt(3) (D-025). Needed before phase 2 limits.
- Owner to confirm: voltage-drop formula source (cited now as IEC 60364-5-52:2009 Annex G, unverified, D-035).
- Owner to supply for phase 1: voltage-drop formula source document and limit values with their source (step 03); riser-diagram drawing conventions (sheet size, what each feeder label shows) or a sample approved riser drawing (step 04); preferred DXF layer names (step 05).
- Owner to supply: one approved real project (riser diagram, load schedule, voltage-drop table); phase 1 gate ran synthetic only; needed by phase 2 step 05 (first audit).
- Owner to supply: sample cable ampacity values with their source (catalogue or document name); needed by phase 1 step 01.
- Owner to decide: lightning-protection method and lighting input data source; needed by phase 4.
- Owner to name: who confirms regulation limits (`verified` flag) and which distribution company's templates come first; needed by phase 2 steps 02 and 03 (both stop and ask).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- Comparing DXF only within one process: hid ezdxf set-order nondeterminism (D-039); compare across processes.

## Handoff notes (last 3)

### 01-rule-engine — done (see git log)
- What exists: ampergate/rules/model.py (`Rule`, `ProfileHeader`, `Profile`), rules/profile.py (`load_profile`, `list_profiles`, `apply_profile`), rules/none, rules/illustrative, CLI `rules list|show`, docs/rules.md; `Spec.limit_origins`, `Finding.limit_origin`
- Next step will use: a new folder rules/tr-interior/ with profile.yaml + rule files (schema in docs/rules.md); `Profile.counts()` for verified/total
- Run: uv run ampergate rules show illustrative --lang tr
- Decision: D-040; ampergate/rules/__init__ no longer re-exports builtin (import cycle spec.load -> rules.profile)

### 07-phase1-gate — done (cf9033c)
- What exists: scripts/gate_phase1.py (25 items, in CI), evals/phase1_gate.json (PASS, reference project: synthetic only), docs/steps/phase-2/01..06, phase-end report
- Next step will use: rules/builtin.py `run_checks`, spec `limits` (D-026), Finding fields, profile name in `project.profile`
- Run: uv run python scripts/gate_phase1.py
- Decision: none new; phase 2 steps 02, 03, 05 stop and ask the owner

### 06-tables — done (c273d07)
- What exists: ampergate/layout/tables.py (`build_tables`, `layout_tables`, `format_cell`), layout/tables.yaml (columns, page grid), render/xlsx.py (`render_xlsx`), CLI `tables --lang --out` (AGD/SVG/DXF per page + XLSX), goldens load-schedule-1/voltage-drop-1 AGD + xlsx sha256; DXF class-order fix
- Next step will use: commands validate, calc, check, riser, tables; scripts/gate_phase0.py as the pattern for gate_phase1.py
- Run: uv run ampergate tables examples/apartment-block.yaml --lang tr --out out/
- Decision: D-038, D-039
- Preview (tr, voltage-drop page 2): title with page 2/2, 9 columns with Turkish headers, 36 rows, four notes (draft, illustrative pack, formula unverified, limits unverified)
