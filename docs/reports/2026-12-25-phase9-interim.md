# ampergate progress report — 2026-12-25 — phase 9 interim

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 9 (short-circuit and selectivity) was chosen on the owner's delegation (D-069). Four
working steps are done: supply source and impedances, maximum fault current against breaking
capacity, minimum fault current against instantaneous trip, and a simplified selectivity check.
Method after IEC 60909-0:2016 and IEC 60364-4-41; every constant and assumption is unverified.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 9/01 supply-impedance | feed023 | `supply.source` (network or transformer); source and cable impedances. |
| 9/02 max-fault-currents | 08b39f9 | Ik3max per busbar; AG-SC-001 breaking capacity; short-circuit table. |
| 9/03 min-fault-disconnection | 166b942 | Ik1min at line ends vs instantaneous trip; AG-SC-002. |
| 9/04 selectivity | see STATUS | Rated-current ratio (AG-SEL-101) and short-circuit zone (AG-SEL-102). |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 280 / green | 269 | green |
| CI on main | green to 8/05 | green | green |
| Seeded faults detected | 28 / 28 | 25 / 25 | all |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |

## New decisions
- D-069 phase 9 choice; D-070 impedance model; D-071 breaking capacity; D-072 minimum fault;
  D-073 simplified selectivity.

## Risks and open points
- Supply fault level must come from the distribution company letter (example uses 6 kA, invented).
- Assumptions to confirm: theta_e 160 degC, PE equal to phase conductor, infinite MV network.
- No regulation value for the selectivity ratio; tr-interior skips AG-SEL-101.
- Short-circuit selectivity needs vendor tables (private packs, D-065).
- Fixed a latent i18n bug: AG-LUX-001 text used {limit}, which the finding line does not pass.

## Next
- 9/05 phase 9 gate.
- Needed from the user: a real connection letter (Ik at the supply point) and confirmation of the method.
