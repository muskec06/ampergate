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
| enclosures.yaml | `enclosures` (key -> description, rows, modules_per_row, mounting surface\|flush, ip) |

Search path (first match wins): `AMPERGATE_DATA_PATH`, packs shipped in the wheel, this folder.
A spec selects a pack with `project.data_pack`; its `installation` keys must exist in the pack.
`ampergate data list`, `ampergate data show <pack>`.

`illustrative/` holds invented values for tests only (`illustrative: true`); reports say so.
