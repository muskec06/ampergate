# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-1/03-voltage-drop](steps/phase-1/03-voltage-drop.md)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-15 phase 0 phase end](reports/2026-12-15-phase-0-phase-end.md)
**Finished phases:** 0 (history: [phase-0](history/phase-0.md))

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 6 | done |
| 1 | Riser diagram | 7 | active |
| 2 | Rule profile TR | 6 | pending |
| 3 | Compensation and earthing | 6 | pending |
| 4 | Lighting and lightning protection | 6 | pending |
| 5 | Modular panel | 6 | pending |
| 6 | Agent interface | 5 | pending |
| 7 | Import and audit | 5 | pending |
| 8 | Main panel | 5 | pending |

## Phase 1 — Riser diagram

| Step | State | Commit |
| --- | --- | --- |
| [01-data-packs](steps/phase-1/01-data-packs.md) | done | 24f083c |
| [02-cable-breaker-selection](steps/phase-1/02-cable-breaker-selection.md) | done | (see note) |
| [03-voltage-drop](steps/phase-1/03-voltage-drop.md) | pending | |
| [04-riser-layout](steps/phase-1/04-riser-layout.md) | pending | |
| [05-dxf-renderer](steps/phase-1/05-dxf-renderer.md) | pending | |
| [06-tables](steps/phase-1/06-tables.md) | pending | |
| [07-phase1-gate](steps/phase-1/07-phase1-gate.md) | pending | |

## Open items

- Owner to confirm (phase 0 modelling choices): demand = factor x subtree installed power (D-024); phase imbalance = max deviation from mean / mean (D-025); phase voltage = U/sqrt(3) (D-025). Needed before phase 2 limits.
- Owner to supply for phase 1: voltage-drop formula source document and limit values with their source (step 03); riser-diagram drawing conventions (sheet size, what each feeder label shows) or a sample approved riser drawing (step 04); preferred DXF layer names (step 05).
- Owner to supply: one approved real project (riser diagram, load schedule, voltage-drop table) as a reference case; needed by phase 1 gate.
- Owner to supply: sample cable ampacity values with their source (catalogue or document name); needed by phase 1 step 01.
- Owner to decide: lightning-protection method and lighting input data source; needed by phase 4.
- Owner to name: who confirms regulation limits (`verified` flag) and which distribution company's templates come first; needed by phase 2.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none

## Handoff notes (last 3)

### 02-cable-breaker-selection — done (see git log)
- What exists: ampergate/calc/select.py (`select`, Selection, SelectionResult; inequalities in docstring), CalcResult.selection, spec `project.defaults`, structured `cable`/`breaker`, `limits.cable_breaker_coordination` and `min_cross_section_mm2`, rules AG-SEL-001..005
- Next step will use: `calc.selection.items[id].cable` (type, mm2) -> `pack.cable_types[type].sizes` r/x ohm/km; feeder/circuit length_m; CalcResult currents
- Run: uv run ampergate check examples/apartment-block.yaml --out out/
- Decision: D-034
- Open/problem: the coordination rule source in the example is illustrative; owner to name the document (e.g. the regulation article) to cite

### 01-data-packs — done (24f083c)
- What exists: ampergate/data (model.py DataPack/CableType/CableSize/BreakerSeries, load.py `load_pack`, `list_packs`, search path), data/illustrative (invented), spec `project.data_pack` + circuit `installation` with key checks, Report.data_pack shown in summary, CLI `data list|show`
- Next step will use: `load_pack(spec.project.data_pack)`, `pack.cable_types[k].sizes[i].ampacity_a[method]`, `pack.breaker_series[k].rated_a`; feeder/circuit `cable`/`breaker` text becomes pack keys
- Run: uv run ampergate data show illustrative --lang tr
- Decision: D-032 (search path, shipped packs), D-033 (illustrative values; owner sample not supplied)
- Open/problem: owner sample ampacities not supplied (open item stays)

### 06-phase0-gate — done (dc964f3)
- What exists: scripts/gate_phase0.py -> evals/phase0_gate.json (17 items, PASS), gate in CI, ampergate/__main__.py, docs/steps/phase-1/01..07, phase 0 report
- Next step will use: data/README.md (pack format), `load_spec`, `calculate`; Feeder.installation and cable/breaker free-text keys become pack keys
- Run: uv run python scripts/gate_phase0.py
- Decision: none new
- Open/problem: owner confirmations and phase 1 data listed under "Open items"; phase 1 continues with the illustrative pack until they arrive
