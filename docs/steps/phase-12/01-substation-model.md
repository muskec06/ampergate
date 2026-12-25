# 01 — Substation section in the spec

**Goal:** The spec describes an own MV/LV substation: MV cells as given by the designer and the transformer, consistent with `supply.source`.

**To do**
- Spec `substation`: id, name, `primary_kv` (as given), `transformer` (id, vector group text; ratings come from `supply.source` of kind transformer), `mv_cells[]` (id, kind incoming|metering|protection|coupling|transformer, label text as given, optional rated_a as given).
- Validation: substation needs a transformer source; unique ids; exactly one transformer cell; i18n.
- Second example `examples/substation-office.yaml` (invented values, marked).

**Done when:** the new example validates; check clean; pushed.

**Out of scope:** MV protection settings, MV cable sizing, MV short-circuit, regulation checks of MV equipment (no cited source).
