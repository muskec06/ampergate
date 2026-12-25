# Phase 8 history

Older handoff notes.

### 01-catalogue-model — done (957175a)
- What exists: data/model.py (`Device`, `DeviceTables`, `DataPack.devices`), loader reads devices.yaml, data/illustrative/devices.yaml (6 invented rows), docs/research/vendor-catalogues.md (vendors seen in TR, licence position, private-pack how-to); tests/test_devices.py
- Next step will use: `pack.devices` filtered by kind "mccb", rated_a, poles; dimensions for the layout
- Run: uv run ampergate data show illustrative
- Decision: D-065 (vendor data only in private packs until redistribution is granted)
- Open: owner picks first vendors and whether to ask for redistribution permission

### 02-mccb-dimensions — done (1ebaede)
- What exists: ampergate/calc/maindevices.py (`main_devices`, `choose_device`, `MainDevicesResult`, `MainDevice`), `CalcResult.main_devices`, rule AG-MCCB-001 (`_main_devices`), table `main_devices`, seed main-incoming-too-large; tests/test_main_devices.py (hand case 103.83 A -> 160 A)
- Next step will use: `calc.main_devices.devices` (rated_a, loss_w_per_pole, poles, dimensions) for busbar and heat loss
- Run: uv run ampergate tables examples/apartment-block.yaml --out out/
- Decision: D-066; Open: devices fixed by the spec (given) not supported yet

## Phase 8 — Main panel

| Step | State | Commit |
| --- | --- | --- |
| [01-catalogue-model](steps/phase-8/01-catalogue-model.md) | done | 957175a |
| [02-mccb-dimensions](steps/phase-8/02-mccb-dimensions.md) | done | 1ebaede |
| [03-busbar-heat](steps/phase-8/03-busbar-heat.md) | done | daf0319 |
| [04-main-panel-layout](steps/phase-8/04-main-panel-layout.md) | done | 9c4965a |
| [05-phase8-gate](steps/phase-8/05-phase8-gate.md) | done | 2c5f423 |
| deferred: [phase-2/05-first-audit](steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

### 03-busbar-heat — done (daf0319)
- What exists: data `Busbar`/busbars.yaml, `Enclosure.max_dissipation_w`; maindevices.py busbar choice, `MainDevice.load_a/loss_w`, `MainDevicesResult.busbar*/loss_w/enclosure/max_dissipation_w`, `LOSS_SOURCE`; rules AG-BUS-001, AG-HEAT-001; seed main-heat-loss; hand cases in tests/test_main_devices.py
- Next step will use: `calc.main_devices` (devices with width/height_mm, busbar, enclosure) for the front-view layout
- Run: uv run ampergate check examples/apartment-block.yaml --out out/
- Decision: D-067 (loss method unverified; owner to name the reference)

### 04-main-panel-layout — done (9c4965a)
- What exists: ampergate/layout/main_panel.py (`layout_main_panel`, `grid`) + main_panel.yaml, CLI `main-panel`, goldens main-panel.agd.json/.tr.svg; tests/test_main_panel.py (outgoing MCCB drawn at catalogue size / scale)
- Next step will use: `layout_main_panel`, `calc.main_devices`, seeds main-incoming-too-large / main-heat-loss for the gate
- Run: uv run ampergate main-panel examples/apartment-block.yaml --out out/
- Decision: D-068

### 05-phase8-gate — done (2c5f423)
- What exists: scripts/gate_phase8.py (12 items, ~5 s, CI) -> evals/phase8_gate.json; STATUS "After the scheduled plan" with the later candidates; phase-8 phase-end report with all owner items
- Next step will use: owner's choice of a later candidate, or real data for the open items
- Run: uv run python scripts/gate_phase8.py --no-ci-check
- Open: every regulation limit and catalogue value is still unverified (D-043)
