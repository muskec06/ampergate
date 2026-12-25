# 01 — Supply source and impedance model

**Goal:** The spec states what feeds the building (distribution network short-circuit level or an own transformer), and code turns it, plus the cable data, into impedances.

**To do**
- `supply.source` (optional): `network` (ik_ka at the supply point, with its source text) or `transformer` (sn_kva, uk_pct, optional pk_w), each with `source` and `verified`.
- `ampergate/calc/shortcircuit.py`: source impedance (network: Z_Q from I"kQ, X_Q = 0.995 Z_Q, R_Q = 0.1 X_Q; transformer: Z_T from uk, R_T from Pk) and per-element cable impedance from the pack R and X per km; method constants cite IEC 60909-0:2016, unverified.
- Hand-checked impedance cases in tests; i18n for new validation messages.

**Done when:** example spec with a network source gives hand-checked impedances; check clean; pushed.

**Out of scope:** fault currents per panel (02), protection checks (03, 04), MV side modelling.
