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
| [04-phase12-gate](steps/phase-12/04-phase12-gate.md) | done | (see note) |
| deferred: [phase-2/05-first-audit](steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |
