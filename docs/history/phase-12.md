# Phase 12 — MV/LV substation single-line (history)

### 01-substation-model — done (62a4f9d)
- What exists: spec `Substation`, `SubTransformer`, `MvCell` (SpecFile/Spec.substation; checks in expand `_check_site`); examples/substation-office.yaml (160 kVA, 3 MV cells, panels main/f1/f2/plant); tests/test_substation.py
- Next step will use: `spec.substation`, `spec.supply.source` (sn_kva, uk_pct), `calc.panels[root].demand_w/power_factor`, `calc.main_devices.devices[0]`
- Run: uv run ampergate check examples/substation-office.yaml --out out/
- Decision: D-083 (phase 12), D-084

## Phase 12 — MV/LV substation single-line

Chosen by the owner (D-083). Remaining later candidate: plumbing riser diagrams.

| Step | State | Commit |
| --- | --- | --- |
| [01-substation-model](steps/phase-12/01-substation-model.md) | done | 62a4f9d |
| [02-transformer-loading](steps/phase-12/02-transformer-loading.md) | done | cf14b69 |
| [03-mv-single-line](steps/phase-12/03-mv-single-line.md) | done | d9a4567 |
| [04-phase12-gate](steps/phase-12/04-phase12-gate.md) | done | 9671a22 |
| deferred: [phase-2/05-first-audit](steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

### 02-transformer-loading — done (cf14b69)
- What exists: ampergate/calc/transformer.py (`transformer()` -> `TrResult`, CalcResult.transformer); rules AG-TR-001/002; profile check transformer_loading_pct (IL-TR-LOAD 80 %); table `transformer`; seed tr-overloaded (base substation-office)
- Next step will use: `calc.transformer` (sn_kva, vector_group, primary_kv, incoming_device/rated_a), `spec.substation.mv_cells`, root panel feeders from calc
- Run: uv run ampergate check examples/substation-office.yaml --out out/
- Decision: D-085; hand case 40.62 kVA / 25.39 % / I_n 230.94 A

### 03-mv-single-line — done (d9a4567)
- What exists: ampergate/layout/substation_sld.py (`layout_substation_sld(spec, calc)`) + substation_sld.yaml; CLI `substation-diagram`; goldens substation-office.substation-sld.*; describe knows substation/transformer/cell ids
- Next step will use: `layout_substation_sld`, `calc.transformer`, seed tr-overloaded
- Run: uv run ampergate substation-diagram examples/substation-office.yaml --out out/
- Decision: D-086

### 04-phase12-gate — done (9671a22)
- What exists: scripts/gate_phase12.py (9 items, ~6 s, CI) -> evals/phase12_gate.json; STATUS "After phase 12"; phase-12 phase-end report
- Next step will use: owner's choice (plumbing risers), or real data for the open items
- Run: uv run python scripts/gate_phase12.py --no-ci-check
- Open: transformer loading limit illustrative only; MV cells not checked (D-083)
