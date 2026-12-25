# Phase 8 history

Older handoff notes.

### 01-catalogue-model — done (957175a)
- What exists: data/model.py (`Device`, `DeviceTables`, `DataPack.devices`), loader reads devices.yaml, data/illustrative/devices.yaml (6 invented rows), docs/research/vendor-catalogues.md (vendors seen in TR, licence position, private-pack how-to); tests/test_devices.py
- Next step will use: `pack.devices` filtered by kind "mccb", rated_a, poles; dimensions for the layout
- Run: uv run ampergate data show illustrative
- Decision: D-065 (vendor data only in private packs until redistribution is granted)
- Open: owner picks first vendors and whether to ask for redistribution permission
