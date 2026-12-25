# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-9/05-phase9-gate](steps/phase-9/05-phase9-gate.md)
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-25 phase 9 interim](reports/2026-12-25-phase9-interim.md)
**Finished phases:** 0, 1, 2, 3, 4, 5, 6, 7, 8 (history: [phase-0](history/phase-0.md), [phase-1](history/phase-1.md), [phase-2](history/phase-2.md), [phase-3](history/phase-3.md), [phase-4](history/phase-4.md), [phase-5](history/phase-5.md), [phase-6](history/phase-6.md), [phase-7](history/phase-7.md), [phase-8](history/phase-8.md))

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
| 8 | Main panel | 5 | done |
| 9 | Short-circuit and selectivity | 5 | active |

## Phase 9 — Short-circuit and selectivity

Chosen by the agent on the owner's delegation (D-069). Remaining later candidates: weak-current
and plumbing riser diagrams, MV/transformer single-line diagram, generator sizing.

| Step | State | Commit |
| --- | --- | --- |
| [01-supply-impedance](steps/phase-9/01-supply-impedance.md) | done | feed023 |
| [02-max-fault-currents](steps/phase-9/02-max-fault-currents.md) | done | 08b39f9 |
| [03-min-fault-disconnection](steps/phase-9/03-min-fault-disconnection.md) | done | 166b942 |
| [04-selectivity](steps/phase-9/04-selectivity.md) | done | (see note) |
| [05-phase9-gate](steps/phase-9/05-phase9-gate.md) | pending | |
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

- Owner to confirm (phases 4-8): lumen-method reference (D-050); lightning option A (D-052); spare-ratio source and catalogue data for modules/enclosures (D-053, D-054); stated voltage drop own vs cumulative (D-064); first vendors and catalogue licence (D-065, docs/research/vendor-catalogues.md); heat-loss method and enclosure dissipation reference (D-067); DWG support and converter licence; a few real riser DXF files for import tuning.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- Comparing DXF only within one process: hid ezdxf set-order nondeterminism (D-039); compare across processes.

## Handoff notes (last 3)

### 04-selectivity — done (see git log)
- What exists: shortcircuit.py `SelPair` (ratio, current_selective), `ShortCircuitResult.pairs`, `FaultPoint.rated_a`, SEL_SOURCE; profile check `selectivity_ratio` (IL-SELECT 1.6); rules AG-SEL-101/102; table selectivity; seed sel-ratio-low; baseline lists the new example findings; test that rule texts use only element/value/unit (fixed AG-LUX-001)
- Next step will use: `calc.short_circuit` (points, pairs), seeds sc-breaking-exceeded / sc-min-fault-low / sel-ratio-low
- Run: uv run pytest -q tests/test_shortcircuit.py
- Decision: D-073

### 03-min-fault-disconnection — done (166b942)
- What exists: shortcircuit.py `ik1min_a`, THETA_E_C, MIN_SOURCE; `FaultPoint.ik1min_a/instant_trip_a`; BreakerSeries.instant_trip_x (illustrative B 5, C 10, MCCB 10); rule AG-SC-002 (+ fix hints); table columns; seed sc-min-fault-low; 3 older seeds list the new side effect
- Next step will use: `FaultPoint` (location, ik3max_ka, instant_trip_a), selection breaker ratings per element, parent panel chain
- Run: uv run pytest -q tests/test_shortcircuit.py
- Decision: D-072

### 02-max-fault-currents — done (08b39f9)
- What exists: shortcircuit.py `short_circuit` -> `ShortCircuitResult` (ik3max_ka per panel, `FaultPoint` per device), `ik3max_ka`; CalcResult.short_circuit; BreakerSeries.breaking_ka; rules AG-SC-001/003 (+ fix hints, `supply` section kind); table short_circuit (XLSX sheet, report); seed sc-breaking-exceeded
- Next step will use: `impedances(...).at[circuit id]` (circuit end), `C_MIN`, `FaultPoint`, table short_circuit for new columns
- Run: uv run ampergate check examples/apartment-block.yaml --out out/
- Decision: D-071
