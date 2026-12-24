# Phase 4 history

Older handoff notes.

### 01-rooms-luminaires — done (7fd261f)
- What exists: spec `Room`, `CitedValue`, `Reflectances` (spec/model.py), `rooms` in SpecFile/Spec; id and panel checks in expand `_check_site`; pack `luminaire_types` (data/model.py `LuminaireType`, `UfTable`), data/illustrative/luminaires.yaml; check_pack validates room luminaire keys; both examples have r-office and r-corridor
- Next step will use: `spec.rooms`, `pack.luminaire_types[key]` (flux_lm, power_w, utilisation.points [room index, UF])
- Run: uv run ampergate validate examples/apartment-block.yaml
- Decision: D-049 (required lux and MF are cited spec values; no standard table shipped)
