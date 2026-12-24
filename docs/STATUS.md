# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-4/03-lightning-method](steps/phase-4/03-lightning-method.md) — waits for the owner (method and documents); 04 and 06 follow it
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-24 phase 3 phase-end](reports/2026-12-24-phase-3-phase-end.md)
**Finished phases:** 0, 1, 2, 3 (history: [phase-0](history/phase-0.md), [phase-1](history/phase-1.md), [phase-2](history/phase-2.md), [phase-3](history/phase-3.md))

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 6 | done |
| 1 | Riser diagram | 7 | done |
| 2 | Rule profile TR | 7 | done (05 deferred) |
| 3 | Compensation and earthing | 6 | done |
| 4 | Lighting and lightning protection | 6 | active |
| 5 | Modular panel | 6 | pending |
| 6 | Agent interface | 5 | pending |
| 7 | Import and audit | 5 | pending |
| 8 | Main panel | 5 | pending |

## Phase 4 — Lighting and lightning protection

| Step | State | Commit |
| --- | --- | --- |
| [01-rooms-luminaires](steps/phase-4/01-rooms-luminaires.md) | done | 7fd261f |
| [02-lumen-method](steps/phase-4/02-lumen-method.md) | done (draft, unverified) | ff04661 |
| [03-lightning-method](steps/phase-4/03-lightning-method.md) | pending | |
| [04-lightning-drawing](steps/phase-4/04-lightning-drawing.md) | pending | |
| [05-calculation-report](steps/phase-4/05-calculation-report.md) | done (lightning section pending 03) | (see note) |
| [06-phase4-gate](steps/phase-4/06-phase4-gate.md) | pending | |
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

### 05-calculation-report — done (see git log)
- What exists: ampergate/report/calcreport.py (`build_report`, `CalcReport`, `collect_sources`), render/html.py (`render_report_html`), render/xlsx.py (`render_report_xlsx`), CLI `report --lang --out`, goldens tests/golden/*.report.*.html, tests/test_calcreport.py
- Next step will use: add the lightning table to `build_tables` and drop "report.pending.lightning" in `build_report`
- Run: uv run ampergate report examples/apartment-block.yaml --out out/
- Decision: D-051 (HTML + XLSX, no PDF dependency); done out of order because 03 waits for the owner

### 02-lumen-method — done (ff04661)
- What exists: ampergate/calc/lighting.py (`lighting`, `light_room`, `room_index`, `utilisation`, `LightingResult`), CalcResult.lighting, Room.count, findings AG-LUX-001/002 (rules/builtin.py `_lighting`), lighting table (AGD + XLSX sheet), tests/test_lighting.py, seeds too-few-luminaires and uf-reflectance-mismatch (19/19)
- Next step will use: CalcResult pattern; the 03 step must first get the lightning-protection method from the owner
- Run: uv run ampergate tables examples/apartment-block.yaml --out out/
- Decision: D-050; formula reference unconfirmed (candidate: İTÜ EUT339 "Lumen Method" notes, password-protected PDF)

### 01-rooms-luminaires — done (7fd261f)
- What exists: spec `Room`, `CitedValue`, `Reflectances` (spec/model.py), `rooms` in SpecFile/Spec; id and panel checks in expand `_check_site`; pack `luminaire_types` (data/model.py `LuminaireType`, `UfTable`), data/illustrative/luminaires.yaml; check_pack validates room luminaire keys; both examples have r-office and r-corridor
- Next step will use: `spec.rooms`, `pack.luminaire_types[key]` (flux_lm, power_w, utilisation.points [room index, UF])
- Run: uv run ampergate validate examples/apartment-block.yaml
- Decision: D-049 (required lux and MF are cited spec values; no standard table shipped)
