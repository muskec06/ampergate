
### 01-rule-engine — done (93390d5)
- What exists: ampergate/rules/model.py (`Rule`, `ProfileHeader`, `Profile`), rules/profile.py (`load_profile`, `list_profiles`, `apply_profile`), rules/none, rules/illustrative, CLI `rules list|show`, docs/rules.md; `Spec.limit_origins`, `Finding.limit_origin`
- Next step will use: a new folder rules/tr-interior/ with profile.yaml + rule files (schema in docs/rules.md); `Profile.counts()` for verified/total
- Run: uv run ampergate rules show illustrative --lang tr
- Decision: D-040; ampergate/rules/__init__ no longer re-exports builtin (import cycle spec.load -> rules.profile)
