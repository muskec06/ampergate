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
