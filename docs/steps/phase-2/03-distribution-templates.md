# 03 — Distribution-company template fields

**Goal:** Title block and form fields required by the first distribution company's templates.

**To do**
- STOP AND ASK which distribution company comes first and get its template (open item in STATUS).
- Spec `site`/`project` fields for the title block (owner, address, parcel, engineer, chamber number) as data; drawing title block filled from them through i18n labels.
- Template as data (`ampergate/layout/templates/<company>.yaml`): sheet size, title block grid, mandatory fields; missing mandatory field -> finding.
- Tests: title block golden for the template; missing-field finding.

**Done when:** check clean; riser and tables use the template; pushed.

**Out of scope:** submission formats beyond DXF/PDF.
