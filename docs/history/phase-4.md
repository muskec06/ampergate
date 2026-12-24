# Phase 4 history

## Phase 4 — Lighting and lightning protection

| Step | State | Commit |
| --- | --- | --- |
| [01-rooms-luminaires](../steps/phase-4/01-rooms-luminaires.md) | done | 7fd261f |
| [02-lumen-method](../steps/phase-4/02-lumen-method.md) | done (draft, unverified) | ff04661 |
| [03-lightning-method](../steps/phase-4/03-lightning-method.md) | done (option A, D-052) | a58d996 |
| [04-lightning-drawing](../steps/phase-4/04-lightning-drawing.md) | done | 3deb04a |
| [05-calculation-report](../steps/phase-4/05-calculation-report.md) | done (lightning section pending 03) | b718dc8 |
| [06-phase4-gate](../steps/phase-4/06-phase4-gate.md) | done | b8b35cb |
| deferred: [phase-2/05-first-audit](../steps/phase-2/05-first-audit.md) | deferred | runs when the owner supplies an approved project |

Older handoff notes.

### 01-rooms-luminaires — done (7fd261f)
- What exists: spec `Room`, `CitedValue`, `Reflectances` (spec/model.py), `rooms` in SpecFile/Spec; id and panel checks in expand `_check_site`; pack `luminaire_types` (data/model.py `LuminaireType`, `UfTable`), data/illustrative/luminaires.yaml; check_pack validates room luminaire keys; both examples have r-office and r-corridor
- Next step will use: `spec.rooms`, `pack.luminaire_types[key]` (flux_lm, power_w, utilisation.points [room index, UF])
- Run: uv run ampergate validate examples/apartment-block.yaml
- Decision: D-049 (required lux and MF are cited spec values; no standard table shipped)

### 02-lumen-method — done (ff04661)
- What exists: ampergate/calc/lighting.py (`lighting`, `light_room`, `room_index`, `utilisation`, `LightingResult`), CalcResult.lighting, Room.count, findings AG-LUX-001/002 (rules/builtin.py `_lighting`), lighting table (AGD + XLSX sheet), tests/test_lighting.py, seeds too-few-luminaires and uf-reflectance-mismatch (19/19)
- Next step will use: CalcResult pattern; the 03 step must first get the lightning-protection method from the owner
- Run: uv run ampergate tables examples/apartment-block.yaml --out out/
- Decision: D-050; formula reference unconfirmed (candidate: İTÜ EUT339 "Lumen Method" notes, password-protected PDF)

### 05-calculation-report — done (b718dc8)
- What exists: ampergate/report/calcreport.py (`build_report`, `CalcReport`, `collect_sources`), render/html.py (`render_report_html`), render/xlsx.py (`render_report_xlsx`), CLI `report --lang --out`, goldens tests/golden/*.report.*.html, tests/test_calcreport.py
- Next step will use: add the lightning table to `build_tables` and drop "report.pending.lightning" in `build_report`
- Run: uv run ampergate report examples/apartment-block.yaml --out out/
- Decision: D-051 (HTML + XLSX, no PDF dependency); done out of order because 03 waits for the owner

### 03-lightning-method — done (a58d996)
- What exists: spec `Lightning`, `CitedCount` (spec/model.py), electrode refs checked in expand; ampergate/calc/lightning.py (`lightning`, `LightningResult`), CalcResult.lightning; AG-LPS-001/002 (rules/builtin.py `_lightning`); lightning table; report includes it (pending list now empty); seeds 21/21
- Next step will use: `calc.lightning` (designed_down, mesh_m, lines_along_length/width), `spec.lightning` (length_m, width_m, electrodes)
- Run: uv run ampergate tables examples/apartment-block.yaml --out out/
- Decision: D-052 (option A decided by the agent at the owner's request; values cited in spec, geometry only)

### 04-lightning-drawing — done (3deb04a)
- What exists: ampergate/layout/lightning.py (`layout_lightning`, `perimeter_point`), layout/lightning.yaml (scale list, plan area), CLI `lightning --out`, describe knows ref "lightning"; goldens tests/golden/apartment-block.lightning.*
- Next step will use: CLI `lightning`, `report`, `tables` for the phase 4 gate
- Run: uv run ampergate lightning examples/apartment-block.yaml --out out/
- Decision: roof plan drawn to the first scale in the list that fits; down conductors evenly along the perimeter from the lower-left corner

### 06-phase4-gate — done (b8b35cb)
- What exists: scripts/gate_phase4.py (20 items, in CI) -> evals/phase4_gate.json PASS; docs/steps/phase-5/01..06; phase 4 phase-end report
- Next step will use: panel/circuit device data in the spec (breakers, RCDs, poles), data pack pattern, table builder
- Run: uv run python scripts/gate_phase4.py --no-ci-check
- Decision: phase 5 module widths and enclosures start as illustrative pack data; real catalogue data needs the owner (licence)
