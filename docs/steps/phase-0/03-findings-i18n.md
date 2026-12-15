# 03 — Findings and i18n

**Goal:** One findings format, a short summary and bilingual strings.

**To do**
- `ampergate/report/model.py`: Finding (rule id, severity: error | warning | info, element id, value, limit, unit, source, verified), Report (spec hash, profile, findings in a fixed order).
- `ampergate/report/write.py`: `findings.json` and `summary.txt` (at most 30 lines: counts, then one line per finding); exit codes 0 no errors, 1 errors, 2 could not run.
- `ampergate/i18n`: `en.yaml`, `tr.yaml`, `t(key, lang, **args)`; missing key raises. Test: both files have the same key set and the same placeholders.
- Two structural checks to prove the path (no regulation limits): `AG-SPEC-001` panel without circuits or children, `AG-BAL-001` phase imbalance above a threshold given in the spec (default from the example, marked illustrative).
- `ampergate check <spec.yaml> --lang en|tr --out out/` runs calc + checks and writes the report.
- An unverified limit prints "(unverified)" / "(doğrulanmadı)" in the summary.

**Done when:** check clean; the example gives a committed golden findings.json; summary correct in both languages; pushed.

**Out of scope:** rule files and profiles (phase 2), any regulation value.
