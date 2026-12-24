# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-3/04-earth-resistance](steps/phase-3/04-earth-resistance.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-24 phase 2 phase-end](reports/2026-12-24-phase-2-phase-end.md)
**Finished phases:** 0, 1, 2 (history: [phase-0](history/phase-0.md), [phase-1](history/phase-1.md), [phase-2](history/phase-2.md))

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 6 | done |
| 1 | Riser diagram | 7 | done |
| 2 | Rule profile TR | 7 | done (05 deferred) |
| 3 | Compensation and earthing | 6 | active |
| 4 | Lighting and lightning protection | 6 | pending |
| 5 | Modular panel | 6 | pending |
| 6 | Agent interface | 5 | pending |
| 7 | Import and audit | 5 | pending |
| 8 | Main panel | 5 | pending |

## Phase 3 — Compensation and earthing

| Step | State | Commit |
| --- | --- | --- |
| [01-site-compensation-spec](steps/phase-3/01-site-compensation-spec.md) | done | e8d21b4 |
| [02-reactive-power](steps/phase-3/02-reactive-power.md) | done (draft, unverified) | 3dc97ee |
| [03-compensation-diagram](steps/phase-3/03-compensation-diagram.md) | done | (see note) |
| [04-earth-resistance](steps/phase-3/04-earth-resistance.md) | pending | |
| [05-earthing-drawing](steps/phase-3/05-earthing-drawing.md) | pending | |
| [06-phase3-gate](steps/phase-3/06-phase3-gate.md) | pending | |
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

### 03-compensation-diagram — done (see git log)
- What exists: ampergate/layout/compensation.py (`layout_compensation(spec, calc) -> Drawing | None`), layout/compensation.yaml (grid), symbols contactor/capacitor/relay, CLI `compensation --out`, goldens tests/golden/apartment-block.compensation.*
- Next step will use: same pattern (grid yaml + `title_block` + symbols) for the earthing drawing
- Run: uv run ampergate compensation examples/apartment-block.yaml --out out/
- Decision: all items ref the bank panel id (steps are not spec elements); relay drawn as a generic box

### 02-reactive-power — done, draft (3dc97ee)
- What exists: ampergate/calc/compensation.py (`compensate`, `choose_steps`, CompResult; formula + source in docstring, unverified), CalcResult.compensation, pack `capacitor_series` (data/illustrative/capacitors.yaml), check `reactive_ratio_pct` with `min_va` bands (TR-REACT-SMALL 33 %, TR-REACT-LARGE 20 %), findings AG-COMP-001/002, compensation table (AGD pages + XLSX sheet)
- Next step will use: `calc.compensation` (steps_var, bank_var, series, panel) for the compensation panel diagram
- Run: uv run pytest -q tests/test_compensation.py
- Decision: D-047; reactive limits read from an EMO paper citing the repealed Müşteri Hizmetleri Yönetmeliği; current EPDK article to confirm; capacitive limit not checked

### 01-site-compensation-spec — done (e8d21b4)
- What exists: spec `Site`/`SoilResistivity`, `Earthing`/`Electrode` (types rod, strip, plate, ring, foundation), `Compensation` (panel, target_power_factor + source, step_series, existing_kvar) in ampergate/spec/model.py; checks in expand.py `_check_site`; both examples carry illustrative values
- Next step will use: `spec.compensation`, `calc.panels[panel].demand_w` and power factor; `spec.earthing.electrodes`, `spec.site.soil_resistivity`
- Run: uv run pytest -q tests/test_spec.py -k site
- Decision: D-046 (electrodes in `earthing`, not `site`)
