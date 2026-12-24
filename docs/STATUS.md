# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-7/05-phase7-gate](steps/phase-7/05-phase7-gate.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-24 phase 7 interim](reports/2026-12-24-phase7-interim.md)
**Finished phases:** 0, 1, 2, 3, 4, 5, 6 (history: [phase-0](history/phase-0.md), [phase-1](history/phase-1.md), [phase-2](history/phase-2.md), [phase-3](history/phase-3.md), [phase-4](history/phase-4.md), [phase-5](history/phase-5.md), [phase-6](history/phase-6.md))

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 6 | done |
| 1 | Riser diagram | 7 | done |
| 2 | Rule profile TR | 7 | done (05 deferred) |
| 3 | Compensation and earthing | 6 | done |
| 4 | Lighting and lightning protection | 6 | done |
| 5 | Modular panel | 6 | done |
| 6 | Agent interface | 5 | done |
| 7 | Import and audit | 5 | active |
| 8 | Main panel | 5 | pending |

## Phase 7 — Import and audit

| Step | State | Commit |
| --- | --- | --- |
| [01-own-dxf-roundtrip](steps/phase-7/01-own-dxf-roundtrip.md) | done | fa17a47 |
| [02-dxf-extraction](steps/phase-7/02-dxf-extraction.md) | done | 9cfbb78 |
| [03-draft-spec-confidence](steps/phase-7/03-draft-spec-confidence.md) | done | 920bce6 |
| [04-diff-report](steps/phase-7/04-diff-report.md) | done | (see note) |
| [05-phase7-gate](steps/phase-7/05-phase7-gate.md) | pending | |
| deferred: [phase-2/05-first-audit](steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

## Open items

- Owner to confirm (end of project, D-043): the 8 questions in docs/research/limits-tr-eu.md ("To confirm by the owner"), against the official regulation text and the TS HD 60364 parts listed there.
- Owner to confirm (phase 0 modelling choices): demand = factor x subtree installed power (D-024); phase imbalance = max deviation from mean / mean (D-025); phase voltage = U/sqrt(3) (D-025). Needed before phase 2 limits.
- Owner to confirm: voltage-drop formula source (cited now as IEC 60364-5-52:2009 Annex G, unverified, D-035).
- Owner to supply for phase 1: voltage-drop formula source document and limit values with their source (step 03); riser-diagram drawing conventions (sheet size, what each feeder label shows) or a sample approved riser drawing (step 04); preferred DXF layer names (step 05).
- Owner to supply: one approved real project (riser diagram, load schedule, voltage-drop table); phase 1 gate ran synthetic only; needed by phase 2 step 05 (first audit).
- Owner to supply: sample cable ampacity values with their source (catalogue or document name); needed by phase 1 step 01.
- Owner to decide (phase 3 steps 02, 04 stop and ask): target power factor source (EPDK reactive-energy rules) and earthing formula/limit source (Topraklamalar Yönetmeliği), or the agent gathers them flagged unverified (D-043); soil resistivity source (measurement report or assumed value).
- Owner to decide: lightning-protection method and lighting input data source; needed by phase 4.
- Owner to confirm: regulation limits and demand rules (D-043, docs/research/limits-tr-eu.md) and the BEDAŞ title block (docs/research/template-bedas.md, 4 questions; a sample approved sheet settles it).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- Comparing DXF only within one process: hid ezdxf set-order nondeterminism (D-039); compare across processes.

## Handoff notes (last 3)

### 04-diff-report — done (see git log)
- What exists: ampergate/importer/diff.py (`audit`, `audit_table`, `DiffRow`, `QUANTITIES`), table `audit` in layout/tables.yaml, CLI `audit <dxf> --spec <confirmed>`; tests/test_audit.py
- Next step will use: tests/dxf_fixtures.py `riser_dxf`, `read_dxf`, `extract`, `build_draft`, `audit` for the gate
- Run: uv run ampergate audit drawing.dxf --spec confirmed.yaml --out out/
- Decision: D-064 (own drop compared; owner to confirm)

### 03-draft-spec-confidence — done (920bce6)
- What exists: ampergate/importer/draft.py (`build_draft`, `Draft`, `SourceEntry`, `Stated`), `Project.import_status`, `_require_confirmed` in CLI check and MCP check, CLI `draft-spec` (spec + .sources.json); tests/dxf_fixtures.py (`riser_dxf`), tests/test_draft.py
- Next step will use: `Draft.stated` (element, kind, values) vs calc selection/voltage_drop for the diff
- Run: uv run ampergate draft-spec <file.dxf> --out out/draft.yaml
- Decision: D-063

### 02-dxf-extraction — done (9cfbb78)
- What exists: ampergate/importer/extract.py (`extract`, `match_text`, `load_rules`, `Extraction`, `Extracted`, `Match`) + extract.yaml; ImportedInsert.attribs; CLI `extract-dxf`; tests/test_extract.py (synthetic fixture built in the test)
- Next step will use: `Extraction.items` (kind, values, x/y, layer) to group values per circuit for a draft spec
- Run: uv run ampergate extract-dxf <file.dxf> --out out/x.json
- Decision: D-062; `describe` is not used on imports (no AGD, D-061): the extraction counts serve instead
