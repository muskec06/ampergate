# 05 — SVG renderer

**Goal:** AGD drawn as SVG for previews and tests, in English and Turkish.

**To do**
- `ampergate/render/style.py`: role -> stroke width, colour, text font as data (`ampergate/render/style.yaml`); one default style.
- `ampergate/render/svg.py`: `render_svg(drawing, lang, style) -> str`; stdlib only; mm units via viewBox; symbols as `<symbol>`/`<use>`; every element carries `data-ref`.
- Text fitted into its reserved box (`textLength` when the estimate is exceeded); test with a long Turkish label.
- Text resolved through i18n at render time; Turkish characters (ç ğ ı İ ö ş ü) tested.
- `ampergate render <file.agd.json> --format svg --lang en|tr --out out/`.
- Visual check for the agent: `scripts/preview.sh <svg>` converts to PNG in /tmp (dev-only subprocess tool; record tool and license in DECISIONS.md, see CLAUDE.md license hygiene) so the session can look at one image per step, not more.
- Tests: golden SVG for the sample drawing in both languages; determinism; every AGD item appears once.

**Done when:** check clean; golden SVGs committed; one preview looked at and described in the handoff note; pushed.

**Out of scope:** DXF (phase 1), layout, PDF.
