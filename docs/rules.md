# Rule profiles

A rule profile sets the limits of the built-in checks. Limits are data; the comparison is code
(ampergate/rules/builtin.py). `project.profile` in the spec names the profile; an unknown name is
a spec error. `ampergate rules list` and `ampergate rules show <name>` print what is installed.

**Search path** (first match wins): folders in `AMPERGATE_RULES_PATH`, profiles shipped in the
wheel (`ampergate/_rules`), the repository's `rules/` folder.

**Folder:** `rules/<name>/profile.yaml` plus the rule files it lists.

```yaml
# profile.yaml
name: illustrative            # equals the folder name
version: "1"
description: ...
status: illustrative          # illustrative | draft | verified
data_pack: illustrative       # optional; used when the spec names no data pack
rule_files: [limits.yaml]
```

```yaml
# limits.yaml
rules:
  - id: IL-VD-FINAL           # unique in the profile
    check: voltage_drop_pct   # phase_imbalance_pct | cable_breaker_coordination | min_cross_section_mm2 | voltage_drop_pct
    applies_to: final         # per-kind checks only: feeder|lighting|socket|fixed-load|motor (+ final for voltage drop)
    value: 4                  # not for cable_breaker_coordination
    unit: "%"                 # fixed per check: % / none / mm2 / %
    scope: cumulative         # voltage_drop_pct only: segment | cumulative
    source: "document, year, article/table"
    verified: false           # true only after the owner confirmed the value against the source
```

**Demand rules** (`demand_methods:` in a rule file; selected by a panel's `demand_method`):
`kind: bands` (`bands: [{up_to_w, factor}]`, last `up_to_w: null`, optional `min_demand_w`) or
`kind: by-count` (`counts: <method>`, `count_bands: [{from_count, to_count, factor}]`): the factor
for the number of counted panels below, applied to their installed power. Each with `id`,
`source`, `verified`, `note`; they count in the profile's verified/total.

**reactive_ratio_pct** (unit `%`, field `min_va` instead of `applies_to`): most inductive reactive
power after compensation as % of active power; the rule with the largest `min_va` not above the
bank panel's apparent demand applies (key `reactive_ratio_pct.<min_va>`). Spec `limits.reactive_ratio_pct`
(a list) replaces all profile reactive rules. Findings AG-COMP-001 (above limit), AG-COMP-002
(target power factor not reached with the step series).

**earth_resistance_ohm** (unit `ohm`): limit for AG-EARTH-001/002. **panel_spare_pct** (unit `%`):
spare DIN-rail modules added per panel in the module count (phase 5); spec `limits.panel_spare_pct`
replaces it. **selectivity_ratio** (no unit): smallest rated-current ratio upstream/downstream for
overload-zone selectivity, AG-SEL-101 (phase 9); no regulation value is known to the agent, so only
the illustrative profile sets one and tr-interior reports the check as not checked.
**transformer_loading_pct** (unit `%`): highest transformer loading from the building demand,
AG-TR-001 (phase 12); illustrative profile only.

**Precedence:** a limit in the spec `limits` section replaces the profile rule with the same key
(check, plus `.kind` for per-kind checks). Each finding carries `limit_origin`: `profile`, `spec`
or `builtin` (structural checks without a limit).

**Kind before fallback:** for a circuit the limit of its own kind is used first, `final` only
when there is none, whichever side (spec or profile) sets them. A spec `final` therefore does
not override a profile `socket` rule; to override it, set `socket` in the spec as well.

**Shipped profiles:** `none` (no rules; only structural checks run unless the spec gives limits),
`illustrative` (invented values for tests and examples, all unverified). 

**Turkish profile:** `rules/tr-interior/` (draft, D-043): limits from Elektrik İç Tesisleri
Yönetmeliği, each unverified with a `note` on what to confirm; research and the confirmation
list: docs/research/limits-tr-eu.md.
