# 01 — Generator spec section and catalogue data

**Goal:** The spec says which panels and circuits a standby generator backs; the data pack lists generator sets.

**To do**
- Spec `generator`: id, `panels` (backed panels, their whole subtree through the panel demand), `circuits` (extra backed circuits), optional `derating` (cited value, site derating from the manufacturer), optional `motor_start_multiple` (cited value).
- Data pack `generators.yaml`: key, vendor, rated_kva, rated_power_factor, rating (standby|prime), motor_start_kva with dip_pct (optional), source, verified; illustrative rows only.
- Validation: unknown panel/circuit ids; i18n.

**Done when:** example spec has a generator section that validates; pack loads; check clean; pushed.

**Out of scope:** sizing (02), motor starting (03), drawing (04).
