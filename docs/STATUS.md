# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md -> "Session routine".

**Next step:** [phase-0/06-phase0-gate](steps/phase-0/06-phase0-gate.md)
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** [2026-12-15 phase 0 interim](reports/2026-12-15-phase-0-interim.md)
**Finished phases:** none

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 6 | active |
| 1 | Riser diagram | 7 | pending |
| 2 | Rule profile TR | 6 | pending |
| 3 | Compensation and earthing | 6 | pending |
| 4 | Lighting and lightning protection | 6 | pending |
| 5 | Modular panel | 6 | pending |
| 6 | Agent interface | 5 | pending |
| 7 | Import and audit | 5 | pending |
| 8 | Main panel | 5 | pending |

## Phase 0 — Foundation

| Step | State | Commit |
| --- | --- | --- |
| [01-spec-schema](steps/phase-0/01-spec-schema.md) | done | 35623a2 |
| [02-calc-core](steps/phase-0/02-calc-core.md) | done | 1a6707f |
| [03-findings-i18n](steps/phase-0/03-findings-i18n.md) | done | a2f386d |
| [04-agd-format](steps/phase-0/04-agd-format.md) | done | b9307bd |
| [05-svg-renderer](steps/phase-0/05-svg-renderer.md) | done | (see note) |
| [06-phase0-gate](steps/phase-0/06-phase0-gate.md) | pending | |

## Open items

- Owner to supply: one approved real project (riser diagram, load schedule, voltage-drop table) as a reference case; needed by phase 1 gate.
- Owner to supply: sample cable ampacity values with their source (catalogue or document name); needed by phase 1 step 01.
- Owner to decide: lightning-protection method and lighting input data source; needed by phase 4.
- Owner to name: who confirms regulation limits (`verified` flag) and which distribution company's templates come first; needed by phase 2.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none

## Handoff notes (last 3)

### 05-svg-renderer — done (see git log)
- What exists: ampergate/render/style.py + style.yaml (role -> stroke), render/svg.py (`render_svg(drawing, lang, style)`), CLI `render --format svg --lang --out`, scripts/preview.sh (SVG -> /tmp/preview.png), golden tests/golden/sample.{en,tr}.svg
- Next step will use: `render_svg`, scripts/golden.sh (regenerates every golden file), scripts/preview.sh for the gate's visual check
- Run: uv run ampergate render tests/golden/sample.agd.json --lang tr --out out/ && bash scripts/preview.sh out/sample.tr.svg
- Decision: D-030 (preview tool), D-031 (text placement and fitting)
- Preview looked at (sample, tr): frame, title "Kolon şeması", panel box with P1 label, blue wires, two breakers with load arrows and "1000 W"/"2000 W", rotated Turkish label upright-reading bottom-to-top, 3-row table "Linye / Güç (W)"; y-flip and arc direction correct

### 04-agd-format — done (b9307bd)
- What exists: ampergate/drawing/model.py (Drawing, items, TextContent, SymbolDef), io.py (`dump_agd`, `read_agd`, `write_agd`, `symbols(*names)`), textwidth.py (`text_width`, `box_width`), describe.py, symbols.yaml (6 symbols), CLI `describe --spec`, docs/agd.md, tests/agd_sample.py + tests/golden/sample.agd.json
- Next step will use: `read_agd(path)`, `item_box()`, Text.anchor/box_w for fitting, Drawing.symbols shapes, role -> style map in the renderer
- Run: uv run ampergate describe tests/golden/sample.agd.json --spec examples/apartment-block.yaml
- Decision: D-028 (coordinates, roles, embedded symbols), D-029 (width factors)

### 03-findings-i18n — done (a2f386d)
- What exists: ampergate/i18n (`t(key, lang, **args)`, en.yaml/tr.yaml), report/model.py (Finding, Report, Skipped), report/write.py (`findings_json`, `summary_text`), rules/builtin.py (`run_checks`, `spec_hash`; AG-SPEC-001, AG-BAL-001), CLI `check --lang --out`
- Next step will use: `t()` for drawing labels; `spec_hash(spec)` for the AGD header; scripts/golden.sh regenerates all golden files
- Run: uv run ampergate check examples/apartment-block.yaml --lang tr --out out/
- Decision: D-026 (findings/hash/limits), D-027 (pydantic messages stay English)
