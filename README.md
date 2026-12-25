# ampergate

Electrical building documents from a text spec: riser diagram, load schedule,
voltage-drop table, compensation, earthing, lighting and lightning-protection
calculations and panel layouts, with every result checked against cited limits.

An agent (or a person) writes a short YAML spec of the installation.
Deterministic code calculates, checks, lays out and draws. Drawings are kept
in a small diffable format (AGD) and rendered to SVG and DXF. Interface in
English, output in English or Turkish.

**Status:** early development; phases 0-14 of docs/PROJECT.md are done, phase 15 (drawing quality) runs. The calculations, findings,
tables and drawings listed below work end to end on the example specs (AGD, SVG, DXF, PDF, XLSX,
HTML; English and Turkish). Every limit, cable, breaker, pipe and catalogue value shipped so far is
illustrative or unverified, and no real project has been compared yet: the output is not usable for
design.

```bash
uv run ampergate check examples/apartment-block.yaml --out out/    # calc + findings
uv run ampergate riser examples/apartment-block.yaml --out out/    # riser diagram
uv run ampergate tables examples/apartment-block.yaml --out out/   # all tables (AGD, SVG, DXF, XLSX)
uv run ampergate compensation examples/apartment-block.yaml --out out/  # compensation diagram
uv run ampergate earthing examples/apartment-block.yaml --out out/ # earthing scheme
uv run ampergate report examples/apartment-block.yaml --out out/   # calculation report (HTML, XLSX)
uv run ampergate lightning examples/apartment-block.yaml --out out/  # lightning protection scheme
uv run ampergate panels examples/apartment-block.yaml --out out/   # panel front views
uv run ampergate main-panel examples/apartment-block.yaml --out out/  # main panel pre-design (1:5)
uv run ampergate generator-diagram examples/apartment-block.yaml --out out/  # standby supply single-line
uv run ampergate weak-current examples/apartment-block.yaml --out out/  # weak-current riser per system
uv run ampergate plumbing examples/apartment-block.yaml --out out/  # plumbing riser per riser
uv run ampergate project-set examples/apartment-block.yaml --out out/set  # numbered sheet set with cover
uv run ampergate substation-diagram examples/substation-office.yaml --out out/  # MV/LV single-line
uv run ampergate rules list                                        # rule profiles
uv run ampergate spec describe examples/apartment-block.yaml common-l1   # one element as JSON
uv run ampergate fix-plan examples/apartment-block.yaml            # findings with candidate fields
uv run ampergate mcp                                               # MCP server (stdio) for agents
uv run ampergate import-dxf out/riser.en.dxf --out out/riser.import.json  # read a DXF back
uv run ampergate draft-spec drawing.dxf --out out/draft.yaml       # draft spec from a DXF (confirm it)
uv run ampergate audit drawing.dxf --spec out/draft.yaml --out out/  # drawing vs calculation
```

Agents write the spec with docs/skills/spec-writer.md.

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
