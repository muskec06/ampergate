# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-8/04-main-panel-layout](steps/phase-8/04-main-panel-layout.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-24 phase 7 phase-end](reports/2026-12-24-phase-7-phase-end.md)
**Finished phases:** 0, 1, 2, 3, 4, 5, 6, 7 (history: [phase-0](history/phase-0.md), [phase-1](history/phase-1.md), [phase-2](history/phase-2.md), [phase-3](history/phase-3.md), [phase-4](history/phase-4.md), [phase-5](history/phase-5.md), [phase-6](history/phase-6.md), [phase-7](history/phase-7.md))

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
| 7 | Import and audit | 5 | done |
| 8 | Main panel | 5 | active |

## Phase 8 — Main panel

| Step | State | Commit |
| --- | --- | --- |
| [01-catalogue-model](steps/phase-8/01-catalogue-model.md) | done | 957175a |
| [02-mccb-dimensions](steps/phase-8/02-mccb-dimensions.md) | done | 1ebaede |
| [03-busbar-heat](steps/phase-8/03-busbar-heat.md) | done | (see note) |
| [04-main-panel-layout](steps/phase-8/04-main-panel-layout.md) | pending | |
| [05-phase8-gate](steps/phase-8/05-phase8-gate.md) | pending | |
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

### 03-busbar-heat — done (see git log)
- What exists: data `Busbar`/busbars.yaml, `Enclosure.max_dissipation_w`; maindevices.py busbar choice, `MainDevice.load_a/loss_w`, `MainDevicesResult.busbar*/loss_w/enclosure/max_dissipation_w`, `LOSS_SOURCE`; rules AG-BUS-001, AG-HEAT-001; seed main-heat-loss; hand cases in tests/test_main_devices.py
- Next step will use: `calc.main_devices` (devices with width/height_mm, busbar, enclosure) for the front-view layout
- Run: uv run ampergate check examples/apartment-block.yaml --out out/
- Decision: D-067 (loss method unverified; owner to name the reference)

### 02-mccb-dimensions — done (1ebaede)
- What exists: ampergate/calc/maindevices.py (`main_devices`, `choose_device`, `MainDevicesResult`, `MainDevice`), `CalcResult.main_devices`, rule AG-MCCB-001 (`_main_devices`), table `main_devices`, seed main-incoming-too-large; tests/test_main_devices.py (hand case 103.83 A -> 160 A)
- Next step will use: `calc.main_devices.devices` (rated_a, loss_w_per_pole, poles, dimensions) for busbar and heat loss
- Run: uv run ampergate tables examples/apartment-block.yaml --out out/
- Decision: D-066; Open: devices fixed by the spec (given) not supported yet

### 01-catalogue-model — done (957175a)
- What exists: data/model.py (`Device`, `DeviceTables`, `DataPack.devices`), loader reads devices.yaml, data/illustrative/devices.yaml (6 invented rows), docs/research/vendor-catalogues.md (vendors seen in TR, licence position, private-pack how-to); tests/test_devices.py
- Next step will use: `pack.devices` filtered by kind "mccb", rated_a, poles; dimensions for the layout
- Run: uv run ampergate data show illustrative
- Decision: D-065 (vendor data only in private packs until redistribution is granted)
- Open: owner picks first vendors and whether to ask for redistribution permission
