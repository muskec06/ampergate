# ampergate — Project Document

> Planning: claude.ai chat, 13–15 December 2026. Update this file when the plan changes.

## 1. Summary

ampergate generates and checks the electrical documents of a building from a
short text spec: riser diagram (kolon şeması), load schedule (yükleme
cetveli), voltage-drop table, the calculation set a project file needs
(compensation, earthing, lighting, lightning protection) with their diagrams,
then panel layouts. Every drawing that can be derived from the spec is part
of the product; drawing on architectural floor plans is not.

Thesis: these documents are topology plus arithmetic, not geometry. Reading
existing DWG files is the hard, unreliable part; generating from a spec is
easy to make exact. So an agent writes a small spec, deterministic code
calculates, checks, lays out and draws, and the same rule engine can audit a
design made by someone else once it is expressed as a spec.

## 2. Users

- First user: the owner, on the building projects of a construction firm
  (producing drafts and auditing drawings received from design offices).
- Target: contractors, small design offices and panel builders in Turkey who
  want fast drafts and repeatable checks; later other IEC 60364 countries
  through rule profiles.

## 3. Market position (researched 13 December 2026)

| Group | Examples | Why not the same thing |
| --- | --- | --- |
| Funded AI MEP platforms | Endra, Augmenta, WSCAD Electrix AI | Large commercial buildings, Revit, control cabinets; not Turkish practice |
| Light SLD tools | Kopperfield (NEC), EleCAD (AS/NZS), SmartSLD | Other regulations, template or GUI driven |
| Turkish CAD tools | FalcoCAD, Pwire, AmperOfis | Draw the plan by hand first; no agent interface, no text spec |
| Open source | uniwire (alpha, no DXF, no Turkish profile), QElectroTech, schemdraw | Closest idea is uniwire; study its format, do not copy code |
| Vendor panel configurators | ABB, Schneider, Siemens, Hager, Legrand | Locked to one catalogue |

Gap: agent-native, spec-first generation with a Turkish rule profile, DXF in
local office conventions, the full calculation set, and audit of third-party
designs. Drawings are a core output, generated from the spec; ampergate does
not compete as an interactive CAD editor.

## 4. Scope

| In scope | Out of scope |
| --- | --- |
| Spec (YAML) for residential and small commercial LV installations | Floor-plan drawing, device placement on plans |
| Load, demand, current, cable, breaker, voltage-drop, phase-balance calculations | Short-circuit and selectivity studies (later, if demanded) |
| Compensation, earthing, lighting (lumen method per room) and lightning-protection calculations with tables and diagrams | Luminaire and device placement on floor plans; photometric simulation |
| Rule profiles with cited limits; findings report | Any claim of compliance or approval |
| AGD drawings rendered to SVG and DXF; tables to DXF and XLSX | DWG output or input; PDF sign/stamp workflows |
| Modular panel layout (phase 5); main panel pre-design (phase 8) | IEC 61439 design verification (panel builder's duty) |
| Assisted import of DXF/PDF into a draft spec with owner confirmation (phase 7) | Unattended parsing of third-party drawings |

## 5. Pipeline and the AGD format

```
description ──agent──> spec.yaml ─> model ─> calc ─> findings.json + summary
                                      │        └──> tables (load schedule, voltage drop)
                                      └─> layout ─> drawing.agd.json ─> SVG (preview, tests)
                                                                    └─> DXF (delivery)
foreign DXF/PDF ──assisted import (phase 7)──> draft spec ──owner confirms──> same pipeline
```

AGD ("ampergate drawing") is the project's own drawing format: a small JSON
scene description between layout and renderers.

- Content: sheet (size, scale, title block fields), a symbol table defined
  once, and a flat list of items: `line`, `polyline`, `rect`, `circle`,
  `arc`, `text`, `symbol` (reference + position), `table`.
- Every item has `ref` (the spec element id it draws) and `role` (wire,
  device, label, frame, table). Renderers map roles to layers, colours and
  line weights; AGD holds no styling.
- Text items hold an i18n key plus arguments, or literal data from the spec;
  language is chosen at render time.
- One sheet per file, any size (riser diagrams are often long sheets); a
  document set is several AGD files.
- Text items carry a reserved box (width, height); layout uses an own width
  estimate and renderers fit the text into the box, so results do not depend
  on installed fonts.
- Coordinates in mm with 0.01 mm rounding, keys sorted, items in a fixed
  order: same spec gives a byte-identical file.
- The source spec hash is stored in the header; the DXF renderer embeds the
  spec itself so our own DXF files import back without loss.

Why a new format instead of drawing straight into DXF:
- Golden tests compare small text files; a layout change shows as a diff.
- An agent can inspect a drawing cheaply (`ampergate describe`) without
  vision and without reading DXF.
- One layout, many outputs (SVG, DXF, later PDF or web viewer).
- Import (phase 7) normalises foreign drawings into the same item list
  before extraction.

Limits: AGD is an internal interchange format. Nobody else reads it, so DXF
and PDF stay the delivery formats, and agents never write AGD by hand.

## 6. Modules

| Module | Content | Phase |
| --- | --- | --- |
| ampergate/spec | pydantic model, YAML loader, validation, stable ids | 0 |
| ampergate/calc | loads, demand, currents; later cables, breakers, voltage drop | 0–1 |
| ampergate/report | Finding model, JSON writer, summary printer, exit codes | 0 |
| ampergate/i18n | en/tr string tables, key lookup | 0 |
| ampergate/drawing | AGD model, symbol table, describe | 0 |
| ampergate/render | SVG (phase 0), DXF and XLSX (phase 1) | 0–1 |
| ampergate/layout | riser diagram and table layout | 1 |
| ampergate/rules | rule engine, profiles from rules/*.yaml | 2 |
| ampergate/calc (compensation, earthing) | reactive power and capacitor steps; earth resistance by electrode type | 3 |
| ampergate/calc (lighting, lightning) | lumen method per room; lightning protection inputs and calculation | 4 |
| ampergate/panel | module count, enclosure choice, panel layout | 5 |
| ampergate/agent | describe/patch commands, skill and MCP server | 6 |
| ampergate/importer | own-DXF round trip, assisted extraction | 7 |

## 7. Phases and steps

Step files exist for phase 0. The gate step of each phase writes the step
files of the next phase from this list.

| Phase | Name | Steps |
| --- | --- | --- |
| 0 | Foundation | spec schema; calc core; findings and i18n; AGD format; SVG renderer; gate |
| 1 | Riser diagram | data packs (cable and breaker tables, schema with source and verified) plus one illustrative pack; cable and breaker selection; voltage drop; riser layout; DXF renderer (Turkish text, layers); load schedule and voltage-drop tables (DXF + XLSX); gate |
| 2 | Rule profile TR | rule engine and rules/*.yaml schema; Turkish interior-installations profile with cited, owner-verified limits; distribution-company template fields; seeded-fault evaluation; first audit of a real project from a hand- or agent-written spec; gate |
| 3 | Compensation and earthing | spec sections `site` and `compensation`; reactive power, target power factor and capacitor steps; compensation panel diagram; earth resistance for the electrode types in the profile; earthing diagram and table; gate |
| 4 | Lighting and lightning protection | `rooms` in the spec and luminaire data pack; lumen-method calculation and lighting table; lightning-protection method chosen with the owner, inputs and calculation; protection scheme drawing; one calculation report holding every table; gate |
| 5 | Modular panel | module counting from poles; enclosure selection with spare ratio; row layout rules; panel front view AGD; BOM and label list; gate |
| 6 | Agent interface | describe and patch by element id; natural language to spec skill; MCP server; fix loop on findings; gate |
| 7 | Import and audit | own-DXF round trip; DXF text/block extraction into AGD; assisted draft spec with confidence flags; drawing-vs-calculation diff report; gate |
| 8 | Main panel | vendor catalogue data model; MCCB dimensions; busbar and heat-loss estimate; main panel pre-design layout; gate |
| 9 | Short-circuit and selectivity | supply source and impedances; maximum fault current and breaking capacity; minimum fault and instantaneous trip; simplified selectivity; gate |
| 10 | Generator sizing | generator spec section and catalogue data; continuous sizing; largest motor start; standby single-line diagram; gate |
| 11 | Weak-current risers | weak-current systems in the spec; quantities and table; riser diagram per system; gate |
| 12 | MV/LV substation single-line | substation section in the spec; transformer loading; MV/LV single-line diagram; gate |
| 13 | Plumbing risers | plumbing risers in the spec, fixture data pack; cumulative units and pipe size; riser diagram; gate |
| 14 | Project document set | sheet set with numbering, cover and register; AGD -> PDF renderer; set PDF and manifest; gate |
| 15 | Drawing quality | building levels in the spec and drawing roles (areas, reference lines, busbar, text ranks); riser diagram by storeys with legend; title block, revision table and cover; weak-current and plumbing risers by storeys, device symbols in single-line diagrams; panel fronts and one sheet per panel type; sheet fill check; gate |

Later candidates, not scheduled: web page with an example gallery and drawings where an element shows its
calculation, limit and source on click.

Each calculation of phases 3 and 4 follows the same pattern as phase 1:
inputs in the spec, formula and limits from rule files with cited sources,
table data from data packs, result table plus diagram as AGD. Which method a
calculation uses (for example risk assessment or a simplified method for
lightning protection) is a regulation-interpretation decision: stop and ask.

Audit does not wait for phase 7. From phase 2 a third-party design can be
audited by writing its spec by hand or by an agent that reads the drawing
(the owner confirms the spec). Phase 7 only automates that extraction.

## 8. Verification

- Golden tests: example specs under examples/ with expected findings, tables
  and AGD files committed under tests/golden/.
- Hand-calculated cases: each calculation has at least one test whose expected
  value is worked out in the test's docstring with the formula and source.
- Real projects: approved drawings supplied by the owner become reference
  cases (spec written by hand, results compared with the approved tables).
  Until they exist, results are checked against synthetic examples only and
  reports say so.
- DXF: every generated file passes the ezdxf audit and is read back in tests.
- All of this runs in the session container and in GitHub Actions.

## 9. Risks

| Risk | Mitigation |
| --- | --- |
| Standards tables (cable ampacity etc.) are copyrighted | data packs with recorded source and redistribution right; owner supplies sample values during development (pack stays `verified: false` until confirmed) |
| Four more calculation domains multiply the sources to verify | one domain per step, hand-calculated test per formula, unverified mark until the owner confirms |
| Text width differs between SVG, DXF and CAD fonts | reserved text boxes in AGD; renderers fit text; one tested font per renderer |
| Wrong or outdated regulation limit | cited source per limit, `verified` flag, owner or engineer confirmation |
| Output mistaken for an approved design | scope guard wording, draft mark in title block |
| Office drawing conventions differ | renderer styles as data, start from one real reference project |
| Import errors read as design errors | confirmation step before any check on imported specs |
| Public repo while Actions are needed | AGPL-3.0-only, CLA rule, no proprietary data committed |

## 10. License

AGPL-3.0-only, copyright Mustafa Keceli, commercial licenses sold separately
(LICENSE-COMMERCIAL.md). No external contributions without a signed CLA.
