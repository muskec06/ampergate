# Decisions archive

Replaced decisions moved from docs/DECISIONS.md (rule: past 60 lines).

| D-012 | 2026-12-15 | planning | First scope: residential building riser diagram, load schedule, voltage drop; panels in phase 3, import in phase 5 | Smallest useful product first -> replaced by D-018 |
A changed decision is not deleted; append "-> replaced by D-MMM".
| D-093 | 2026-12-25 | 14/02 | Own AGD -> PDF renderer (render/pdf.py, stdlib only): page in mm via 72/25.4 cm, y-up unchanged, strokes per style role, circles and arcs as cubic Beziers, symbols with cm, text in base-14 Helvetica (WinAnsi + Differences for Gbreve gbreve Idotaccent dotlessi Scedilla scedilla) and Symbol (Greek, radical); squeeze with Tz like SVG textLength; unknown characters print '?'; no dates, no /ID; `render --format pdf` | No LGPL or browser dependency; fonts not embedded (viewers supply base-14), PDF/A out of scope -> replaced by D-095 |
