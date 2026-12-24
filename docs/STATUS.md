# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-2/05-real-audit](steps/phase-2/05-real-audit.md) — needs an approved real project from the owner; otherwise 06 gate
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-24 phase 2 interim](reports/2026-12-24-phase-2-interim.md)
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
| [01-rule-engine](steps/phase-2/01-rule-engine.md) | done | 93390d5 |
| [02-tr-profile](steps/phase-2/02-tr-profile.md) | done (draft, unverified) | 7654c19 |
| [02b-tr-demand-factors](steps/phase-2/02b-tr-demand-factors.md) | done (draft, unverified) | 2b30ba8 |
| [03-distribution-templates](steps/phase-2/03-distribution-templates.md) | done (draft, unverified) | aec43a4 |
| [04-seeded-faults](steps/phase-2/04-seeded-faults.md) | done | 8780bc0 |
| [05-first-audit](steps/phase-2/05-first-audit.md) | pending | |
| [06-phase2-gate](steps/phase-2/06-phase2-gate.md) | pending | |

## Open items

- Owner to confirm (end of project, D-043): the 8 questions in docs/research/limits-tr-eu.md ("To confirm by the owner"), against the official regulation text and the TS HD 60364 parts listed there.
- Owner to confirm (phase 0 modelling choices): demand = factor x subtree installed power (D-024); phase imbalance = max deviation from mean / mean (D-025); phase voltage = U/sqrt(3) (D-025). Needed before phase 2 limits.
- Owner to confirm: voltage-drop formula source (cited now as IEC 60364-5-52:2009 Annex G, unverified, D-035).
- Owner to supply for phase 1: voltage-drop formula source document and limit values with their source (step 03); riser-diagram drawing conventions (sheet size, what each feeder label shows) or a sample approved riser drawing (step 04); preferred DXF layer names (step 05).
- Owner to supply: one approved real project (riser diagram, load schedule, voltage-drop table); phase 1 gate ran synthetic only; needed by phase 2 step 05 (first audit).
- Owner to supply: sample cable ampacity values with their source (catalogue or document name); needed by phase 1 step 01.
- Owner to decide: lightning-protection method and lighting input data source; needed by phase 4.
- Owner to confirm: regulation limits and demand rules (D-043, docs/research/limits-tr-eu.md) and the BEDAŞ title block (docs/research/template-bedas.md, 4 questions; a sample approved sheet settles it).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- Comparing DXF only within one process: hid ezdxf set-order nondeterminism (D-039); compare across processes.

## Handoff notes (last 3)

### 03-distribution-templates — done, draft (aec43a4)
- What exists: ampergate/layout/template.py (`load_template`, `title_block`, `fit_sheet`, `missing_required`), templates generic.yaml + bedas.yaml (v0.1 draft), spec `document` section, `project.template`, finding AG-TPL-001
- Next step will use: `title_block(spec, tpl, corner, filled, hash12)` for every new drawing
- Run: uv run pytest -q tests/test_template.py
- Decision: D-045; BEDAŞ required fields = EİTPHY 2003 Md. 11 minimum; others optional (docs/research/template-bedas.md)
- Open/problem: BEDAŞ's own template not public (bedas.com.tr unreachable from container); XLSX has no title block

### 02b-tr-demand-factors — done, draft (2b30ba8)
- What exists: spec `DemandMethod`/`PowerBand`/`CountBand`, panel `demand_method`, rules/tr-interior/demand.yaml (TR-DEM-FLAT, TR-DEM-BUILDING), calc `_banded`, by-count demand, `PanelResult.demand_rule`, notes demand-minimum / demand-no-band, load-schedule note for unverified demand rules
- Next step will use: profile data pattern (docs/rules.md) for template fields; `rules show` lists demand rules
- Run: uv run pytest -q tests/test_calc.py -k demand
- Decision: D-044; interpretations flagged in demand.yaml notes and docs/research/limits-tr-eu.md

### 02-tr-profile — done, draft (7654c19)
- What exists: rules/tr-interior (10 rules from Elektrik İç Tesisleri Yönetmeliği Md. 52, 57; all unverified, each with `note`), `Rule.note`, Report.rule_profile (`ProfileRef`, shown in summary), docs/research/limits-tr-eu.md (sources, TR vs IEC values, 8 owner questions, documents to supply)
- Next step will use: Md. 57 a.2 demand factors listed in docs/research/limits-tr-eu.md; profile rule files (docs/rules.md)
- Run: uv run ampergate rules show tr-interior --lang tr
- Decision: D-043 (agent gathers cited values, owner confirms at the end); no phase-imbalance rule (no limit found); fixed loads under 1.5 % (interpretation, flagged)
- Open/problem: official mevzuat.gov.tr text not reachable from the container (timeout); read from the EMO-hosted copy
