# Phase 3 history

## Phase 3 — Compensation and earthing

| Step | State | Commit |
| --- | --- | --- |
| [01-site-compensation-spec](../steps/phase-3/01-site-compensation-spec.md) | done | e8d21b4 |
| [02-reactive-power](../steps/phase-3/02-reactive-power.md) | done (draft, unverified) | 3dc97ee |
| [03-compensation-diagram](../steps/phase-3/03-compensation-diagram.md) | done | 34ed2ff |
| [04-earth-resistance](../steps/phase-3/04-earth-resistance.md) | done (draft, unverified) | 6c5f84d |
| [05-earthing-drawing](../steps/phase-3/05-earthing-drawing.md) | done | 967f52e |
| [06-phase3-gate](../steps/phase-3/06-phase3-gate.md) | done | 74a042c |
| deferred: [phase-2/05-first-audit](../steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

Older handoff notes.


### 01-site-compensation-spec — done (e8d21b4)
- What exists: spec `Site`/`SoilResistivity`, `Earthing`/`Electrode` (types rod, strip, plate, ring, foundation), `Compensation` (panel, target_power_factor + source, step_series, existing_kvar) in ampergate/spec/model.py; checks in expand.py `_check_site`; both examples carry illustrative values
- Next step will use: `spec.compensation`, `calc.panels[panel].demand_w` and power factor; `spec.earthing.electrodes`, `spec.site.soil_resistivity`
- Run: uv run pytest -q tests/test_spec.py -k site
- Decision: D-046 (electrodes in `earthing`, not `site`)

### 02-reactive-power — done, draft (3dc97ee)
- What exists: ampergate/calc/compensation.py (`compensate`, `choose_steps`, CompResult; formula + source in docstring, unverified), CalcResult.compensation, pack `capacitor_series` (data/illustrative/capacitors.yaml), check `reactive_ratio_pct` with `min_va` bands (TR-REACT-SMALL 33 %, TR-REACT-LARGE 20 %), findings AG-COMP-001/002, compensation table (AGD pages + XLSX sheet)
- Next step will use: `calc.compensation` (steps_var, bank_var, series, panel) for the compensation panel diagram
- Run: uv run pytest -q tests/test_compensation.py
- Decision: D-047; reactive limits read from an EMO paper citing the repealed Müşteri Hizmetleri Yönetmeliği; current EPDK article to confirm; capacitive limit not checked

### 03-compensation-diagram — done (34ed2ff)
- What exists: ampergate/layout/compensation.py (`layout_compensation(spec, calc) -> Drawing | None`), layout/compensation.yaml (grid), symbols contactor/capacitor/relay, CLI `compensation --out`, goldens tests/golden/apartment-block.compensation.*
- Next step will use: same pattern (grid yaml + `title_block` + symbols) for the earthing drawing
- Run: uv run ampergate compensation examples/apartment-block.yaml --out out/
- Decision: all items ref the bank panel id (steps are not spec elements); relay drawn as a generic box

### 04-earth-resistance — done, draft (6c5f84d)
- What exists: ampergate/calc/earthing.py (`earth_resistance`, `electrode_resistance`, EarthResult; ETTY Ek-K formulas in docstring, unverified), CalcResult.earthing, Electrode.area_m2 (foundation), check `earth_resistance_ohm`, findings AG-EARTH-001/002/003
- Next step will use: `calc.earthing.electrodes[id]` (formula, d_m, resistance_ohm), lower_bound_ohm, best_single_ohm, soil source
- Run: uv run pytest -q tests/test_earthing.py
- Decision: D-048; no TR earth-resistance limit found (AG-EARTH-001 skipped under tr-interior)

### 05-earthing-drawing — done (967f52e)
- What exists: ampergate/layout/earthing.py (`layout_earthing`), layout/earthing.yaml, symbol `terminal`, CLI `earthing --out`, earthing table (AGD pages + XLSX sheet, notes: formula and soil source, bounds, limit), describe knows electrode ids; goldens tests/golden/apartment-block.earthing.*
- Next step will use: CLI `compensation`, `earthing`, `tables` outputs for the phase 3 gate
- Run: uv run ampergate earthing examples/apartment-block.yaml --out out/
- Decision: scheme is schematic (no conductor sizes: the spec has none yet)

### 06-phase3-gate — done (74a042c)
- What exists: scripts/gate_phase3.py (18 items, in CI) -> evals/phase3_gate.json PASS; 5 new seeds (17/17 detected), eval/reports/2026-12-24-seeded.md; docs/steps/phase-4/01..06; phase 3 phase-end report
- Next step will use: reserved spec section `rooms`, data pack pattern (luminaire_types), profile rule data, table builder
- Run: uv run python scripts/gate_phase3.py --no-ci-check
- Decision: phase 4 steps 01 and 03 stop and ask only for sources D-043 does not cover (copyrighted tables, lightning method choice)
