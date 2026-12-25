# ampergate progress report — 2026-12-25 — phase 10 interim

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 10 (generator sizing) was chosen on the owner's delegation (D-074). Four working steps
are done: generator spec section and set data, continuous sizing, largest motor start and a
standby supply single-line diagram. All inputs (derating, start multiple, sets) are illustrative.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 10/01 generator-model | dff4b9b | Spec `generator` and data pack `generators.yaml`. |
| 10/02 generator-sizing | b5e2905 | Required kVA/kW of backed loads; smallest set; AG-GEN-001. |
| 10/03 motor-starting | 2fa0254 | Load during the largest motor start vs catalogue motor-start kVA; AG-GEN-002. |
| 10/04 generator-diagram | see STATUS | Block single-line: network, generator, transfer switch, backed loads. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 293 / green | 280 | green |
| CI on main | green to 9/05 | green | green |
| Seeded faults detected | 30 / 30 | 28 / 28 | all |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |

## New decisions
- D-074 phase 10 choice; D-075 spec and data model; D-076 sizing; D-077 motor start;
  D-078 single-line diagram.

## Risks and open points
- Derating and motor-start multiple must come from the set maker and the motor data.
- Generator sets in the pack are invented; real ones go into private packs (D-065).
- Backed panels count with their demand factor; the owner confirms this is wanted for standby.

## Next
- 10/05 phase 10 gate.
- Needed from the user: a real generator catalogue page and the site derating source.
