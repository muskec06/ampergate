# ampergate

Electrical building documents from a text spec: riser diagram, load schedule,
voltage-drop table, compensation, earthing, lighting and lightning-protection
calculations and panel layouts, with every result checked against cited limits.

An agent (or a person) writes a short YAML spec of the installation.
Deterministic code calculates, checks, lays out and draws. Drawings are kept
in a small diffable format (AGD) and rendered to SVG and DXF. Interface in
English, output in English or Turkish.

**Status:** early development (phase 0). Nothing here is usable yet.

ampergate produces drafts for a licensed engineer to review. It does not
approve a design and makes no statement of compliance.

## Develop

Python 3.12 and [uv](https://docs.astral.sh/uv/):

```bash
git clone https://github.com/muskec06/ampergate && cd ampergate
bash scripts/setup.sh && bash scripts/check.sh
```

Plan: [docs/PROJECT.md](docs/PROJECT.md) · State: [docs/STATUS.md](docs/STATUS.md)

## License

Copyright (C) 2026 Mustafa Keceli. [AGPL-3.0-only](LICENSE); commercial
licenses on request ([LICENSE-COMMERCIAL.md](LICENSE-COMMERCIAL.md)).
Contributions: see [CONTRIBUTING.md](CONTRIBUTING.md).
