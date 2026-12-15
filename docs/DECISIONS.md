# Permanent decisions

Every session reads this. One line: `D-NNN | date | step | decision | reason`.
A changed decision is not deleted; append "-> replaced by D-MMM".

| No | Date | Step | Decision | Reason |
| --- | --- | --- | --- | --- |
| D-001 | 2026-12-15 | planning | Generate from a spec; no DWG reading and no third-party drawing parsing before phase 5 | DWG conversion blocked earlier work; generation is exact |
| D-002 | 2026-12-15 | planning | No LLM writes coordinates, DXF, SVG or AGD; agents edit the spec only | Repeatable, checkable output |
| D-003 | 2026-12-15 | planning | License AGPL-3.0-only, copyright Mustafa Keceli; commercial licenses sold separately; no contributions without a CLA | Repo is public for Actions; protects the owner's rights |
| D-004 | 2026-12-15 | planning | Dependencies only MIT/BSD/Apache-2.0/PSF; no copied code, symbols or tables | Keeps the right to relicense commercially |
| D-005 | 2026-12-15 | planning | Own core instead of building on uniwire | Its format is a draft, it has no DXF and no Turkish profile; the product value is there |
| D-006 | 2026-12-15 | planning | Own drawing format AGD (JSON, ids, roles, no styling) between layout and renderers; SVG and DXF are renderers | Diffable golden tests, cheap agent inspection, one layout for many outputs |
| D-007 | 2026-12-15 | planning | Code, spec keys, ids and CLI in English; all user-visible strings through i18n with en (default) and tr | Owner's language requirement; international reuse |
| D-008 | 2026-12-15 | planning | Limits and formulas are data with a cited source and a `verified` flag; never from memory | Liability; regulation values must be traceable |
| D-009 | 2026-12-15 | planning | Output is a draft for a licensed engineer; no "compliant"/"safe" wording | Honest positioning |
| D-010 | 2026-12-15 | planning | All tests run in the session container or GitHub Actions; nothing needs the owner's computer or a CAD program | Owner's requirement |
| D-011 | 2026-12-15 | planning | Python 3.12, uv, pydantic v2, typer, pyyaml, ezdxf; ruff, pytest, pyright strict | Same tool chain as the owner's other repos |
| D-012 | 2026-12-15 | planning | First scope: residential building riser diagram, load schedule, voltage drop; panels in phase 3, import in phase 5 | Smallest useful product first -> replaced by D-018 |
| D-013 | 2026-12-15 | review | Spec has panel templates and instances; expansion with stable ids is code | Ten identical flats written once; smaller specs for agents |
| D-014 | 2026-12-15 | review | Table data (cable ampacity, breaker series, catalogues) lives in data packs with source, license and verified flag; standards tables are never committed; an illustrative pack exists for tests | Standards are copyrighted; cable selection in phase 1 needs data before the rule profile |
| D-015 | 2026-12-15 | review | AGD text items carry a reserved box; layout uses an own width estimate; renderers fit text | SVG, DXF and CAD fonts measure text differently |
| D-016 | 2026-12-15 | review | License limits apply to runtime dependencies; dev-only subprocess tools may differ and are recorded here | Avoids blocking preview and test tooling |
| D-017 | 2026-12-15 | review | Audit of third-party designs starts in phase 2 from a hand- or agent-written spec confirmed by the owner; phase 5 only automates extraction | Audit is the owner's main use; it must not wait for import |
| D-018 | 2026-12-15 | review | Scope includes compensation and earthing (phase 3), lighting and lightning protection (phase 4) with tables and diagrams; panels move to phase 5, agent interface 6, import 7, main panel 8 | Owner: a project file needs these calculations |
| D-019 | 2026-12-15 | review | Every drawing derivable from the spec is core output; floor-plan drawing stays out of scope | Owner: drawing is part of the job; plans need architectural DWG input (D-001) |
| D-020 | 2026-12-15 | review | Cable ampacity sample values come from the owner during development; the pack records their source and stays `verified: false` | Standards tables cannot be committed (D-014) |
| D-021 | 2026-12-15 | review | Commits are authored as the owner (GitHub noreply address), set by scripts/setup.sh; no co-author lines | Owner wants to appear as contributor; single copyright holder |
| D-022 | 2026-12-15 | 0/01 | Panels and circuits share one id namespace; template instances get `<group-id>-<n>` (count) or explicit ids; every circuit id is `<panel-id>-<local-id>`; an instance group may replace the template feeder as a whole | Stable ids when flats are added; per-floor feeder lengths without per-flat entries |
| D-023 | 2026-12-15 | 0/01 | Enumerated spec values are Literal strings (not Enum) under pydantic strict mode; `project.power_factor` is required (no built-in default) | Strict mode rejects strings for Enum; no design value is invented in code |
| D-024 | 2026-12-15 | 0/02 | Demand factor is a spec input with source/verified on a panel; demand = f x subtree installed; without one demand = own installed + child demands and the result notes `no-demand-factor` | Factors are design/regulation values, never code constants (D-008) |
| D-025 | 2026-12-15 | 0/02 | Phase voltage = U_LL / sqrt(3); panel phase count from feeder.phases, else single-phase meter -> 1, else supply; greedy balancing (largest first, lightest phase, ties by id/L1..L3); imbalance = max deviation from mean / mean | Deterministic and documented in calc/load.py; rule files may later name other imbalance methods |
| D-026 | 2026-12-15 | 0/03 | Findings are language-independent (text from i18n key `rule.<id>` at render time); spec hash = SHA-256 of the expanded spec as canonical JSON; check limits sit in a spec `limits` section (value, source, verified) until phase 2 profiles; a check without its limit is reported as skipped | Same findings.json for every language; hash stable across YAML formatting; no limit in code |
| D-027 | 2026-12-15 | 0/03 | Spec validation messages (pydantic) stay English; all other CLI and report text goes through i18n | They are for the spec author (agent); translating pydantic messages is not worth it now |
| D-028 | 2026-12-15 | 0/04 | AGD: origin bottom-left, y up (DXF convention; SVG renderer flips); five roles in fixed order frame, table, device, wire, label; a drawing embeds the symbol definitions it uses; text args are strings or integers (layout formats numbers) | Same coordinates as DXF; self-contained files; no float noise in text |
| D-029 | 2026-12-15 | 0/04 | Text width estimate uses own per-character class factors (narrow 0.3, space 0.35, digit/other 0.6, lower 0.55, upper 0.7, wide 0.9) x height | No font metrics (D-015); factors only size boxes and may be tuned with golden updates |
| D-030 | 2026-12-15 | 0/05 | Dev-only preview: scripts/preview.sh renders SVG to PNG with the container's Playwright (Apache-2.0) and Chromium (BSD-3-Clause) as a node subprocess; never imported by the package | No extra install; licenses allowed for dev tools (D-016) |
| D-031 | 2026-12-15 | 0/05 | SVG text: font-size = AGD text height, baseline 0.2 x height above the box bottom (style data), `textLength` + spacingAndGlyphs when the own estimate exceeds the box; renderers sort items with the AGD order before drawing | Fonts differ per viewer (D-015); same output for any item order |
| D-032 | 2026-12-15 | 1/01 | Data packs are found on a search path: AMPERGATE_DATA_PATH, packs shipped in the wheel (repo data/ force-included as ampergate/_packs), then the repo data/ folder; pack files pack.yaml, cables.yaml, breakers.yaml | Owner or customers can add private packs without changing the package |
| D-033 | 2026-12-15 | 1/01 | The illustrative pack uses invented round ampacities and R = 18/mm2 ohm/km; owner sample values (D-020) not supplied yet, so phase 1 continues on the illustrative pack | Tests need tables now; no standard values may be committed |
