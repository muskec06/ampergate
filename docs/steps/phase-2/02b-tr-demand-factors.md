# 02b — Demand factors from the Turkish regulation

**Goal:** The calculation can apply the demand factors of Elektrik İç Tesisleri Yönetmeliği Md. 57 a.2 (draft, unverified, D-043) instead of one hand-written factor per panel.

**To do**
- Rule data in the profile (rules/tr-interior/demand.yaml): flat factor in bands of installed power (60 % up to 8 kW, 40 % above; minimum 3 kW), building factor by number of flats, factors per load type for other buildings; each with source, `verified: false`, note. Schema in ampergate/rules/model.py, documented in docs/rules.md.
- Spec: a panel says which demand method it uses (`demand: {method: flat | building-by-flats | ...}`) or keeps the explicit `demand_factor` (explicit wins).
- Calc: piecewise flat demand, building demand from the count of flat panels below it; result notes name the rule id; calc.json and tables show the factor used.
- Tests: hand-calculated cases (e.g. 10 kW flat -> 8·0.6 + 2·0.4 = 5.6 kW; 5 kW flat -> 3 kW; 10 flats -> 43 %), goldens, both languages.

**Done when:** check clean; example can use the profile's demand rules; pushed.

**Out of scope:** changing the voltage-drop formula (open question 6 in docs/research/limits-tr-eu.md); phase-imbalance limit.
