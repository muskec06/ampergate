# Lightning protection — options for phase 4 step 03 (owner decides)

Status: preparation only. Nothing here is a chosen method, a limit or a formula. Step 03 starts
when the owner picks one option below and supplies (or approves) the source documents.

## Options
| Option | What the calculation gives | Inputs the spec would need | Data concern |
| --- | --- | --- | --- |
| A. Protection level given by the engineer | Air-termination dimensions for the chosen level (rolling-sphere radius, mesh size, protection angle by height), number of down conductors from the perimeter and their spacing | building length, width, height, roof type, protection level | the level-dependent values are standard tables (IEC/TS EN 62305-3): enter only through a data pack with permission |
| B. Risk assessment, then A | Required protection level from a risk calculation, then as A | ground flash density, location factor, building dimensions, use, structure and service data | many factors and tables (IEC/TS EN 62305-2); larger input set; same permission issue |
| C. A Turkish regulation's own method | Whatever that document prescribes | depends on the document | owner names the document and article; agent cites it with `verified: false` (D-043) |

## Fits the product rules
- Drawing (step 04) stays schematic: a box from spec dimensions, air terminals, down conductors,
  test joints, earth electrodes by id from `earthing`. No architectural plans.
- All dimensions and level values carry source and verified flag; findings compare the spec
  (for example down-conductor count or spacing) against those values.

## Needed from the owner
1. Option A, B or C.
2. For A/B: permission and a source for the level tables (data pack), or the values typed by the
   owner with their citation.
3. For C: the document name, date and article numbers.
