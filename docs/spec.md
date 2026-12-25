# Spec reference

A spec is one YAML file. Units: power W, voltage V, length m. Ids: lowercase
`[a-z0-9-]`, unique across panels and circuits. Unknown keys are errors.
**project.template**: drawing template (`ampergate/layout/templates/<name>.yaml`), default `generic`;
`bedas` is a draft for BEDAŞ submissions. It sets sheet sizes (ISO A series, smallest that fits)
and the title block fields; a required field left empty gives finding AG-TPL-001.

**document** (title block data, all optional text): `owner`, `address`, `province`, `district`,
`block` (ada), `parcel`, `map_sheet` (pafta), `stage`, `date`, `revision`, `drawn_by`, `checked_by`,
`designer: {name, title, chamber_no, diploma_no}`. `revisions: [{rev, date, text, by (optional)}]`, oldest
first: every title block lists the last four, the cover all of them; `revision` is then not needed.

**building** (optional, D-098): `levels: [{id, name, elevation_m (optional)}]`, lowest storey first. A panel or
instance group names its storey with `level: <id>`; without it the parent's storey counts; the root panel needs
one. The riser diagram draws the storeys; without `building` it draws one unnamed storey.

**site**: `soil_resistivity: {value (Ω·m), source, measured: bool, verified: bool}`.

**earthing**: `electrodes: [{id, type: rod|strip|plate|ring|foundation, length_m, width_m (plate
only, required there), diameter_mm, thickness_mm, depth_m}]`; ids unique across the spec.

**compensation**: `{panel, target_power_factor, source, verified, step_series, existing_kvar}`;
`panel` must exist. Calculations come in phase 3 steps 02 and 04.

**rooms** (lumen method, D-049): `[{id, name, panel (optional), length_m, width_m, height_m, work_plane_m,
mounting_m (optional, default height_m), required_lux: {value, source, verified}, maintenance_factor: {value,
source, verified}, reflectances: {ceiling, wall, floor}, luminaire}]`; `luminaire` is a key of the data
pack's `luminaire_types`; the designer supplies required illuminance with its source (no standard table is
shipped). Ids unique across the spec.

**lightning** (D-052): `{protection_level: I|II|III|IV, length_m, width_m, height_m, max_mesh_m: {value,
source, verified}, max_down_spacing_m: {value, source, verified}, min_down_conductors: {value, source,
verified}, down_conductors (designed, optional), mesh_m (designed, optional), electrodes: [earth electrode
ids]}`. The level-dependent values are typed by the engineer with their source; no standard table is shipped.

**supply.source** (fault level, D-070): `{kind: network, ik_ka, source, verified}` or `{kind: transformer,
sn_kva, uk_pct, pk_w (optional), source, verified}`. Without it short-circuit is not calculated.

**substation** (own MV/LV substation, D-084; needs `supply.source` of kind transformer, which holds the
ratings): `{id, name, primary_kv, transformer: {id, vector_group}, mv_cells: [{id, kind:
incoming|metering|protection|coupling|transformer, label, rated_a (optional)}]}`; exactly one cell of kind
transformer. Cells are drawn as given, not checked.

**generator** (D-075): `{id, panels: [panel ids, with their subtree], circuits: [full circuit ids],
derating: {value, source, verified}, motor_start_multiple: {value, source, verified}}`; at least one panel or
circuit. Needs a data pack.

**weak_current** (D-080): `systems: [{id, kind: data|phone|tv|intercom|fire-alarm|cctv, name, head,
outlets: {<template or panel id>: count}, cable (label), outlet_allowance_m: {value, source, verified}}]`.
A panel id wins over its template; `head` defaults to the root panel and must be above every space listed.

**plumbing** (D-088): `risers: [{id, kind: cold-water|hot-water|drainage, name, head, fixtures: {<template
or panel id>: {<fixture type>: count}}}]`; fixture types are keys of the data pack's `plumbing.yaml`; keys and
`head` work as for weak current. Needs a data pack.

**document.drawing_prefix** (optional, 1-6 capitals or digits, default `E`): sheet numbers in `project-set`.

Check a file: `ampergate validate spec.yaml`.

**Top level:** `project`, `supply`, `limits` (optional), the optional sections above, `panel_templates` (optional map name -> template), `panels` (list).

**limits** (optional project overrides; the rule profile `project.profile` supplies the rest, docs/rules.md; a key here replaces the profile's): `phase_imbalance_pct: {value, source, verified}` for check
AG-BAL-001; `cable_breaker_coordination: {source, verified}` enables cable/breaker selection (AG-SEL-*);
`min_cross_section_mm2: {feeder|lighting|socket|fixed-load|motor: {value, source, verified}}`.
`voltage_drop_pct: {feeder|lighting|socket|fixed-load|motor|final: {value, scope: segment|cumulative, source,
verified}}` for AG-VD-001 (% of phase voltage; circuits without their own kind use `final`).
A check whose limit is missing is listed as "not checked". Run: `ampergate check spec.yaml --lang tr`.

| project | | supply | |
| --- | --- | --- | --- |
| name | text, required | voltage_v | number > 0 (line-to-line for 3 phases) |
| language | `en` (default) or `tr` | phases | 1 or 3 |
| profile | rule profile under rules/ (`none`, `illustrative`, ...) | system | `TN-C`, `TN-S`, `TN-C-S`, `TT`, `IT` |
| power_factor | 0 < pf <= 1, default for circuits | | |
| data_pack | data pack name (data/README.md), optional | | |
| defaults | `cable_type_1ph`, `cable_type_3ph`, `breaker_series` (list, searched in order), `installation` (pack keys) | | |
| import_status | `draft` (set by `draft-spec`) or `confirmed`; `check` refuses a draft (D-063) | | |

**Panel** (concrete): `id`, `name`, `parent` (omit only on the one root panel), `level` (storey, see building), `feeder`,
and either `declared_power_w` (enough for a riser diagram) or `circuits`, never both.

**Panel** (template instances): `id`, `template`, `parent`, and `count` (ids `<id>-1..<id>-n`)
or `ids` (explicit list). Optional `name` (prefix; default: template name) and `feeder`
(replaces the template feeder as a whole). Load comes from the template only.

**Template** (`panel_templates.<name>`): `name`, `feeder`, `demand_factor`, `declared_power_w` or `circuits`.

**demand_factor** (panel, template or instance group): `{value: 0 < f <= 1, source: text, verified: bool}`;
or **demand_method**: name of a demand rule in the rule profile (e.g. `tr-flat`, `tr-building`), not both.
**enclosure** (panel or template, optional): data pack enclosure key fixed by the designer; without it the smallest pack enclosure holding modules plus spare is chosen (AG-ENC-001/002/003).
Demand = f x installed power of the panel's subtree. Without it demand = own circuits + child demands.

| feeder | | circuit | |
| --- | --- | --- | --- |
| length_m | number > 0, required | id | local id; full id `<panel-id>-<id>` |
| phases | 1 or 3; default 1 behind a single-phase meter, else supply | | |
| cable | `{type, mm2}` pack keys; omit to select | kind | `lighting`, `socket`, `fixed-load`, `motor`, `spare` |
| breaker | `{series, rated_a}` pack keys; omit to select | power_w | total W, or ... |
| meter | `{kind: none / single-phase / three-phase, id}` | count, unit_power_w | ... count x W (together) |
| installation | installation method key from the data pack | phase | `L1`, `L2`, `L3`, `L123` |
| | | length_m | number > 0, optional |
| | | power_factor | overrides project default |
| | | installation | installation method key from the data pack |
| | | cable, breaker | as for feeder; omit to select |

A `spare` circuit needs no power. In a single-phase panel circuits give no `phase`; circuits
without a phase are assigned by the calculation to balance the phases. Errors print one line each:
`panels[floor1].feeder.length_m: Input should be greater than 0`.

## Minimal example

```yaml
project: {name: Two flats, profile: none, power_factor: 0.9}
supply: {voltage_v: 400, phases: 3, system: TN-C-S}
panel_templates:
  flat:
    name: Flat
    feeder: {length_m: 10, meter: {kind: single-phase}}
    circuits:
      - {id: l1, kind: lighting, count: 10, unit_power_w: 60}
      - {id: s1, kind: socket, count: 6, unit_power_w: 300}
      - {id: sp1, kind: spare}
panels:
  - {id: main, name: Main panel}
  - {id: flat, template: flat, parent: main, count: 2}   # flat-1, flat-2
  - {id: lift, name: Lift, parent: main, feeder: {length_m: 30}, declared_power_w: 7500}
```

Full examples: `examples/apartment-block.yaml`, `examples/substation-office.yaml` (own substation).
