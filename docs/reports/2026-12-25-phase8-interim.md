# ampergate progress report — 2026-12-25 — phase 8 interim

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 8 (main panel) has its four working steps done on invented data: a catalogue section in
data packs, MCCB selection with dimensions, busbar choice and device heat loss, and a 1:5 main
panel pre-design drawing. Vendors sold in Türkiye were researched; no catalogue found grants
redistribution, so real catalogue values go into private packs (D-065).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 8/01 catalogue-model | 957175a | devices.yaml schema, illustrative rows, vendor research note. |
| 8/02 mccb-dimensions | 1ebaede | Incoming and MCCB outgoing devices from the catalogue; AG-MCCB-001. |
| 8/03 busbar-heat | daf0319 | Busbar choice (AG-BUS-001); losses at load vs enclosure (AG-HEAT-001). |
| 8/04 main-panel-layout | see STATUS | Main panel front view at 1:5 from catalogue sizes. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 269 / green | 259 | green |
| CI on main | green to 8/03 | green | green |
| Seeded faults detected | 25 / 25 | 23 / 23 | all |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |
| Catalogue data (real / illustrative) | 0 / 1 pack | - | owner's private packs |

## New decisions
- D-065 private vendor packs; D-066 main-panel device selection; D-067 busbar and loss method
  (Joule scaling, unverified); D-068 main panel drawing conventions.

## Risks and open points
- Loss method and enclosure dissipation need the owner's reference (D-067).
- Vendor data licence: ask vendors or keep packs private (docs/research/vendor-catalogues.md).
- Devices fixed in the spec (given MCCB) not supported yet.

## Next
- 8/05 phase 8 gate (closes the scheduled plan).
- Needed from the user: first vendors and a catalogue to build a private pack; loss reference.
