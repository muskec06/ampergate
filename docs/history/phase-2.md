
### 01-rule-engine — done (93390d5)
- What exists: ampergate/rules/model.py (`Rule`, `ProfileHeader`, `Profile`), rules/profile.py (`load_profile`, `list_profiles`, `apply_profile`), rules/none, rules/illustrative, CLI `rules list|show`, docs/rules.md; `Spec.limit_origins`, `Finding.limit_origin`
- Next step will use: a new folder rules/tr-interior/ with profile.yaml + rule files (schema in docs/rules.md); `Profile.counts()` for verified/total
- Run: uv run ampergate rules show illustrative --lang tr
- Decision: D-040; ampergate/rules/__init__ no longer re-exports builtin (import cycle spec.load -> rules.profile)

### 04-seeded-faults — done (8780bc0)
- What exists: ampergate/evaluate/seeded.py (`evaluate_all`, `apply_patch`, `report_md`), eval/seeded/*.yaml (12 seeds + baseline.yaml), scripts/eval_seeded.py, eval/reports/2026-12-15-seeded.md (12/12 detected, 0 false positives)
- Next step will use: seed format (base, patch set/remove/append by id path, expect, also) to turn audit differences into regression seeds; `evaluate_all` for the phase 2 gate
- Run: uv run python scripts/eval_seeded.py
- Decision: D-041; 02 and 03 deferred (owner input pending), 04 done out of order
