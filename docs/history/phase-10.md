# Phase 10 — Generator sizing (history)

### 01-generator-model — done (dff4b9b)
- What exists: spec `Generator` (spec.generator; checks in expand `_check_site`), data `GeneratorSet`/`GeneratorTables`, `DataPack.generator_sets`, data/illustrative/generators.yaml (20/33/66/110 kVA); example backs panel common; tests/test_generator.py
- Next step will use: `spec.generator`, `calc.panels[pid].demand_w/power_factor`, `calc.circuits[cid]`, `pack.generator_sets`
- Run: uv run pytest -q tests/test_generator.py
- Decision: D-074 (phase 10 chosen), D-075
