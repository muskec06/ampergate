# 02 — Transformer loading

**Goal:** Transformer loading from the building demand and the LV rated current against the main incoming device.

**To do**
- S = root panel demand / power factor; loading % = 100 S / S_n; LV rated current I_n = S_n / (sqrt(3) U).
- Profile check `transformer_loading_pct` (illustrative profile only) -> AG-TR-001 (warning); AG-TR-002 (info) when the main incoming device rating is below I_n (transformer capacity not usable).
- Transformer table (XLSX sheet, report); seeded fault.

**Done when:** hand-checked case; seed detected; check clean; pushed.

**Out of scope:** transformer losses and efficiency, ambient derating, parallel transformers.
