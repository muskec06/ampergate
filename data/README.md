# Data packs

Tables used by calculations (cable ampacity, breaker series, later vendor
catalogues). One folder per pack: `data/<pack>/*.yaml` plus `pack.yaml`.

`pack.yaml` records for the whole pack:

| Key | Meaning |
| --- | --- |
| name, version | pack identity |
| source | document or catalogue, publisher, year, table or page |
| license | why this data may be redistributed here |
| verified | true only after the owner confirmed the values against the source |
| illustrative | true for made-up test data; reports then say so |

Never commit tables copied from IEC, TS or EN standards or from vendor
software. A pack without `source` and `license` does not load.

## Files of a pack

| File | Content |
| --- | --- |
| pack.yaml | header above; `name` equals the folder name |
| cables.yaml | `installation_methods` (key -> description), `cable_types` (key -> conductor, insulation, cores, `sizes`: mm2, r_ohm_per_km, x_ohm_per_km, ampacity_a per installation method) |
| breakers.yaml | `breaker_series` (key -> curve, poles, rated_a ascending) |
| capacitors.yaml | `capacitor_series` (key -> description, step_var: unit step sizes in var, max_steps) |
| luminaires.yaml | `luminaire_types` (key -> description, flux_lm, power_w, utilisation: reflectances [ceiling, wall, floor] and points [room index, factor]) |
| modules.yaml | `device_modules` (breaker: poles -> modules, meter: meter kind -> modules) |
| enclosures.yaml | `enclosures` (key -> description, rows, modules_per_row, mounting surface\|flush, ip, optional max_dissipation_w) |
| busbars.yaml | `busbars` (key -> material cu\|al, width_mm, thickness_mm, rated_a, source, verified) |
| generators.yaml | `generator_sets` (key -> vendor, rated_kva, rated_power_factor, rating standby\|prime, motor_start_kva, dip_pct, source, verified) |
| plumbing.yaml | `fixture_types` (key -> supply_units, drainage_units, source, verified), `pipe_steps` (supply\|drainage -> list of dn, max_units, source, verified; max_units rising). Units from TS EN 806-3 / EN 12056-2 enter only as an owner-supplied pack with a license that allows it. |
| devices.yaml | `devices` (key -> vendor, series, kind mccb\|mcb\|switch-disconnector\|busbar\|enclosure, rated_a, poles, breaking_ka, width/height/depth_mm, loss_w_per_pole, source, verified); vendor catalogue data only in private packs unless its licence allows redistribution (docs/research/vendor-catalogues.md) |

Search path (first match wins): `AMPERGATE_DATA_PATH`, packs shipped in the wheel, this folder.
A spec selects a pack with `project.data_pack`; its `installation` keys must exist in the pack.
`ampergate data list`, `ampergate data show <pack>`.

`illustrative/` holds invented values for tests only (`illustrative: true`); reports say so.
