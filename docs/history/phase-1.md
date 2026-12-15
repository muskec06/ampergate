# Phase 1 history

Older handoff notes.

### 01-data-packs — done (24f083c)
- What exists: ampergate/data (model.py DataPack/CableType/CableSize/BreakerSeries, load.py `load_pack`, `list_packs`, search path), data/illustrative (invented), spec `project.data_pack` + circuit `installation` with key checks, Report.data_pack shown in summary, CLI `data list|show`
- Next step will use: `load_pack(spec.project.data_pack)`, `pack.cable_types[k].sizes[i].ampacity_a[method]`, `pack.breaker_series[k].rated_a`; feeder/circuit `cable`/`breaker` text becomes pack keys
- Run: uv run ampergate data show illustrative --lang tr
- Decision: D-032 (search path, shipped packs), D-033 (illustrative values; owner sample not supplied)
- Open/problem: owner sample ampacities not supplied (open item stays)
