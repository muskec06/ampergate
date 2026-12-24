# Phase 4 history

Older handoff notes.

### 01-rooms-luminaires — done (7fd261f)
- What exists: spec `Room`, `CitedValue`, `Reflectances` (spec/model.py), `rooms` in SpecFile/Spec; id and panel checks in expand `_check_site`; pack `luminaire_types` (data/model.py `LuminaireType`, `UfTable`), data/illustrative/luminaires.yaml; check_pack validates room luminaire keys; both examples have r-office and r-corridor
- Next step will use: `spec.rooms`, `pack.luminaire_types[key]` (flux_lm, power_w, utilisation.points [room index, UF])
- Run: uv run ampergate validate examples/apartment-block.yaml
- Decision: D-049 (required lux and MF are cited spec values; no standard table shipped)

### 02-lumen-method — done (ff04661)
- What exists: ampergate/calc/lighting.py (`lighting`, `light_room`, `room_index`, `utilisation`, `LightingResult`), CalcResult.lighting, Room.count, findings AG-LUX-001/002 (rules/builtin.py `_lighting`), lighting table (AGD + XLSX sheet), tests/test_lighting.py, seeds too-few-luminaires and uf-reflectance-mismatch (19/19)
- Next step will use: CalcResult pattern; the 03 step must first get the lightning-protection method from the owner
- Run: uv run ampergate tables examples/apartment-block.yaml --out out/
- Decision: D-050; formula reference unconfirmed (candidate: İTÜ EUT339 "Lumen Method" notes, password-protected PDF)
