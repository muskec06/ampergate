# Phase 2 history

## Phase 2 — Rule profile TR

| Step | State | Commit |
| --- | --- | --- |
| [01-rule-engine](../steps/phase-2/01-rule-engine.md) | done | 93390d5 |
| [02-tr-profile](../steps/phase-2/02-tr-profile.md) | done (draft, unverified) | 7654c19 |
| [02b-tr-demand-factors](../steps/phase-2/02b-tr-demand-factors.md) | done (draft, unverified) | 2b30ba8 |
| [03-distribution-templates](../steps/phase-2/03-distribution-templates.md) | done (draft, unverified) | aec43a4 |
| [04-seeded-faults](../steps/phase-2/04-seeded-faults.md) | done | 8780bc0 |
| [05-first-audit](../steps/phase-2/05-first-audit.md) | deferred (no approved project) | |
| [06-phase2-gate](../steps/phase-2/06-phase2-gate.md) | done | 154af76 |

Older handoff notes.


### 01-rule-engine — done (93390d5)
- What exists: ampergate/rules/model.py (`Rule`, `ProfileHeader`, `Profile`), rules/profile.py (`load_profile`, `list_profiles`, `apply_profile`), rules/none, rules/illustrative, CLI `rules list|show`, docs/rules.md; `Spec.limit_origins`, `Finding.limit_origin`
- Next step will use: a new folder rules/tr-interior/ with profile.yaml + rule files (schema in docs/rules.md); `Profile.counts()` for verified/total
- Run: uv run ampergate rules show illustrative --lang tr
- Decision: D-040; ampergate/rules/__init__ no longer re-exports builtin (import cycle spec.load -> rules.profile)

### 04-seeded-faults — done (8780bc0)
- What exists: ampergate/evaluate/seeded.py (`evaluate_all`, `apply_patch`, `report_md`), eval/seeded/*.yaml (12 seeds + baseline.yaml), scripts/eval_seeded.py, eval/reports/2026-12-15-seeded.md (12/12 detected, 0 false positives)
- Next step will use: seed format (base, patch set/remove/append by id path, expect, also) to turn audit differences into regression seeds; `evaluate_all` for the phase 2 gate
- Run: uv run python scripts/eval_seeded.py
- Decision: D-041; 02 and 03 deferred (owner input pending), 04 done out of order

### 02-tr-profile — done, draft (7654c19)
- What exists: rules/tr-interior (10 rules from Elektrik İç Tesisleri Yönetmeliği Md. 52, 57; all unverified, each with `note`), `Rule.note`, Report.rule_profile (`ProfileRef`, shown in summary), docs/research/limits-tr-eu.md (sources, TR vs IEC values, 8 owner questions, documents to supply)
- Next step will use: Md. 57 a.2 demand factors listed in docs/research/limits-tr-eu.md; profile rule files (docs/rules.md)
- Run: uv run ampergate rules show tr-interior --lang tr
- Decision: D-043 (agent gathers cited values, owner confirms at the end); no phase-imbalance rule (no limit found); fixed loads under 1.5 % (interpretation, flagged)
- Open/problem: official mevzuat.gov.tr text not reachable from the container (timeout); read from the EMO-hosted copy

### 02b-tr-demand-factors — done, draft (2b30ba8)
- What exists: spec `DemandMethod`/`PowerBand`/`CountBand`, panel `demand_method`, rules/tr-interior/demand.yaml (TR-DEM-FLAT, TR-DEM-BUILDING), calc `_banded`, by-count demand, `PanelResult.demand_rule`, notes demand-minimum / demand-no-band, load-schedule note for unverified demand rules
- Next step will use: profile data pattern (docs/rules.md) for template fields; `rules show` lists demand rules
- Run: uv run pytest -q tests/test_calc.py -k demand
- Decision: D-044; interpretations flagged in demand.yaml notes and docs/research/limits-tr-eu.md

### 03-distribution-templates — done, draft (aec43a4)
- What exists: ampergate/layout/template.py (`load_template`, `title_block`, `fit_sheet`, `missing_required`), templates generic.yaml + bedas.yaml (v0.1 draft), spec `document` section, `project.template`, finding AG-TPL-001
- Next step will use: `title_block(spec, tpl, corner, filled, hash12)` for every new drawing
- Run: uv run pytest -q tests/test_template.py
- Decision: D-045; BEDAŞ required fields = EİTPHY 2003 Md. 11 minimum; others optional (docs/research/template-bedas.md)
- Open/problem: BEDAŞ's own template not public (bedas.com.tr unreachable from container); XLSX has no title block

### 06-phase2-gate — done (154af76)
- What exists: scripts/gate_phase2.py (17 items, in CI) -> evals/phase2_gate.json PASS; examples/apartment-block-tr.yaml (tr-interior, TR demand rules, bedas template); docs/steps/phase-3/01..06; phase 2 phase-end report
- Next step will use: reserved spec section `site` (D-045), data pack pattern for capacitor steps, `title_block` for new drawings
- Run: uv run python scripts/gate_phase2.py --no-ci-check
- Decision: 05 first audit deferred until the owner supplies an approved project; gate reports it as not run
