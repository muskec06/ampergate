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
| D-012 | 2026-12-15 | planning | First scope: residential building riser diagram, load schedule, voltage drop; panels in phase 3, import in phase 5 | Smallest useful product first |
