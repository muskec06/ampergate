# 02 — Reactive power and capacitor steps

**Goal:** Reactive power to reach the target power factor and a capacitor step selection.

**To do**
- STOP AND ASK if the owner has a target power factor / penalty limit source (EPDK reactive-energy rules) or wants the agent to gather and flag it (D-043 way: cited, `verified: false`).
- calc: Q = P·(tan φ1 − tan φ2) from the demand at the bank's panel; formula source cited (IEC/textbook, unverified).
- Capacitor steps as a data pack (series of kvar steps; illustrative pack until a manufacturer catalogue with permission exists); choose the smallest set reaching Q.
- Rule in tr-interior: target power factor limit with source; finding when not reached.
- calc.json fields; table rows; i18n; hand-calculated test cases.

**Done when:** check clean; hand cases pass; pushed.

**Out of scope:** harmonic filters, detuned banks, drawing (03).
