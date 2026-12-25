# ampergate — Claude Code rules

ampergate turns a short text description (spec) of a building's low-voltage
installation into calculations, checked findings and drawings: riser diagram
(kolon şeması), load schedule (yükleme cetveli), voltage-drop table, then
compensation, earthing, lighting and lightning-protection calculations with
their diagrams, and panel layouts. An agent writes the spec; deterministic code does
everything else. Goal: produce and review these documents in minutes, then
turn it into a product. Detail: docs/PROJECT.md (never read top to bottom).

## Scope guard (most important rule)
- No LLM writes coordinates, DXF or SVG. Agents write and edit the spec only;
  calculation, layout and rendering are deterministic code.
- Output is a draft for a licensed engineer, never an approved design. Never
  write "compliant" or "safe" in code, reports or docs; write what was
  calculated against which limit from which source.
- Never invent a regulation limit, formula or table value from memory. Each
  one cites its source (document, year, article/table). A value not yet
  confirmed by the owner carries `verified: false` and reports show it as
  unverified.
- No DWG reading and no parsing of third-party drawings before phase 7.
- Drawings derived from the spec are core output. Drawing on architectural
  floor plans (device or luminaire placement) is out of scope.
- License hygiene (the owner keeps the right to sell commercial licenses):
  - Runtime dependencies must be MIT/BSD/Apache-2.0/PSF; anything else: stop
    and ask. No GPL/AGPL code imported, linked or copied.
  - Dev-only tools that the package never imports (for example an SVG to PNG
    converter) may have another license when run as a subprocess; record the
    tool and its license in DECISIONS.md.
  - Do not copy code, symbols or tables from other projects or from vendor
    software. Standards tables (IEC, TS, EN) are copyrighted: never commit
    them. Table data enters only through data packs with a recorded source
    and a license that allows redistribution (data/README.md).
  - Every source file starts with the two header lines in "Tools".

## Core rules
- One data flow: spec -> model -> calc -> findings -> AGD drawing -> renderers.
  Only ampergate/render/ knows output formats (SVG, DXF); only
  ampergate/importer/ knows input formats.
- Rules and limits are data (rules/*.yaml), tables are data packs
  (data/<pack>/*.yaml); neither lives in code. A profile selects both.
- Repeated parts are written once: the spec has panel templates and
  instances; expansion to concrete elements with stable ids is code.
- Layout never depends on font metrics: AGD text items carry a reserved box
  and renderers fit the text into it.
- Units inside: power W, current A, voltage V, cable length m, cross-section
  mm2, drawing coordinates mm.
- Every finding carries: rule id, severity, element id, calculated value,
  limit, source of the limit, verified flag.
- Stable element ids: every spec element has an id; drawings, findings and
  tables refer to it.
- Deterministic output: same spec gives byte-identical AGD, SVG and findings.
- Language: code, keys, ids and CLI are English. Every user-visible string
  (drawing labels, table headers, finding texts) goes through
  ampergate/i18n with `en` (default) and `tr`; no hard-coded label text.
  A test fails when a key is missing in either language.
- All tests run in the session container or GitHub Actions. Nothing may
  need the owner's computer, a CAD program or a GUI.
- out/ is never committed. No secrets in the repo.

## Tools
- Python 3.12, uv, single package `ampergate/`, ruff, pytest, pyright (strict
  on ampergate/), pydantic v2, typer, pyyaml; ezdxf and openpyxl from phase 1.
- Header for every source file:
  `# SPDX-License-Identifier: AGPL-3.0-only`
  `# Copyright (C) 2026 Mustafa Keceli`

## Commands
- bash scripts/setup.sh    (container is temporary: run at the START of every session)
- bash scripts/check.sh    (ruff + pyright + tests; prints summaries only)
- uv run ampergate --help
- python3 scripts/progress.py    (progress summary; raw data for reports)
- CI result of the last push: `gh run list --limit 1` (when gh is available)

## Session routine

### Reading order (only these)
1. docs/STATUS.md — next step and the latest handoff notes
2. docs/DECISIONS.md — permanent decisions
3. docs/steps/<phase>/<NN>-*.md — definition of the step
4. Code files named in the handoff note and the files you will touch
Do not read docs/PROJECT.md top to bottom; grep the section you need.
Do not scan the whole repo.

### One step
- Each session does ONE step at a time. Do not touch what the step file lists
  under "Out of scope".
- If a step is too big for one session, split the step file into NNa/NNb,
  add both to STATUS, do only NNa.
- When unsure, take the most reasonable option, write it in the handoff note
  and continue. A choice with lasting effect also goes into DECISIONS.md.
- Stop and ask where a product, cost, external service, license or
  regulation-interpretation decision is needed.

### Token discipline
- Read files in a targeted way (grep, line ranges); never read the same file
  twice.
- `pytest -q`, `ruff check --quiet`; write long logs to /tmp and look only at
  the last lines or the errors. scripts/check.sh already does this.
- Never read large files (DXF, SVG, lock files, PDFs). Use a short command
  that prints counts or a summary. To inspect a drawing read its AGD file
  with `ampergate describe` (from phase 0 step 04), not the rendered output.
- Final message to the user: at most 10 lines — what was done, test status,
  commit hash, next step. Do not repeat code or file contents.

### main is always green
- Every commit is authored as `Mustafa Keceli
  <52907382+muskec06@users.noreply.github.com>` (scripts/setup.sh sets it;
  check with `git config user.email` before the first commit). No
  `Co-Authored-By` lines.
- Push to main only when tests, ruff and pyright are clean. No pull requests.
- When a step is finished: check -> commit -> `git push origin main`.

### Unfinished step
Before stopping because context is nearly full or a problem cannot be solved:
- Tests green: commit + push main; mark the step "partial" in STATUS.
- Tests red: commit + push to branch `wip/<step-name>`; on main update only
  STATUS ("partial, code on wip/<step-name>").
- In both cases write a "Left" list in the handoff note.

### Handoff note (after every step, in STATUS.md, at most 8 lines)
```
### <step-name> — done|partial (<commit-hash>)
- What exists: <file/module> (<key function/class>), ...
- Next step will use: <interface/signature>
- Run: <one command>
- Decision: <if any; if permanent also in DECISIONS.md>
- Open/problem: <if any>
- Left: <only for a partial step>
```

### STATUS.md upkeep (keep it small)
- STATUS.md holds only the current phase table, the LAST 3 handoff notes and
  "Tried and rejected" (at most 5 lines: approach that failed + why).
- Older handoff notes move to docs/history/<phase>.md; so does the phase
  table when the phase ends.
- The last step of each phase (the gate) also writes the step files of the
  next phase from docs/PROJECT.md section 7 and builds its table in STATUS.

### DECISIONS.md
- One line per decision: `D-NNN | date | step | decision | reason (short)`.
- A changed decision is not deleted; append "-> replaced by D-MMM".
- Past 60 lines, move replaced decisions to docs/history/decisions-archive.md.

### Reporting
- At the end of every phase (required), after every 4 finished steps, or when
  the user asks for a "rapor".
- docs/reports/YYYY-MM-DD-<phase>-<interim|phase-end>.md, at most 40 lines,
  in the docs/reports/TEMPLATE.md format. Raw data: `python3 scripts/progress.py`.
- A report is not a separate session; it goes into the same push as the step
  that triggered it.

### Language
- Everything in the repository is English: code, comments, commit messages,
  docs, STATUS, decisions, reports. Turkish appears only in i18n files, rule
  source citations and example data.
- Reply to the user in Turkish.

## Current phase
Phases 0-14 done; next work is a new phase named by the owner or owner data for open items.
