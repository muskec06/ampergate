# ampergate progress report — 2026-12-24 — phase 6 interim

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last gate result.

## Summary
Phase 6 (agent interface) has its four working steps done: element-level describe/patch, an
NL-to-spec skill with an offline check, an MCP server and a fix plan/loop. No model is called by
the package or CI; agents use the CLI or MCP tools and the engineer decides every change.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 6/01 describe-patch | e47a063 | `spec describe/patch` by element id, validated before write. |
| 6/02 nl-to-spec-skill | d9fb680 | Skill doc, `spec schema`, 3 NL cases with reference specs. |
| 6/03 mcp-server | 153d343 | Standard-library stdio MCP server, 7 tools, no SDK dependency. |
| 6/04 fix-loop | see STATUS | Fix hints as data, `fix-plan`, `fix-loop`, 7 seeded faults fixed. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 247 / green | 225 | green |
| CI on main | green to 6/03 | green | green |
| Golden cases (synthetic / real projects) | 1 / 0 | 1 / 0 | |
| Limits in rule files (verified / total) | 0 / 14 tr-interior | 0 / 14 | all verified |
| Full pipeline run time on the example | 0.9 s (check) | - | < 5 s |

## New decisions
- D-057: canonical YAML on patch, comments lost; template instances refused with the template named.
- D-058: NL-to-spec as skill + offline checker; no model call in package or CI.
- D-059: MCP server without the SDK (no new dependency or licence review).
- D-060: fix hints are data; fix-plan never picks values.

## Risks and open points
- Patch drops YAML comments -> engineers keep the commented original; a comment-keeping YAML
  library would be a new dependency (owner decides).
- MCP protocol written by hand -> tested in process and over stdio; recheck when a client is used.
- All regulation values still unverified -> owner confirmation near the end (D-043).

## Next
- 6/05 phase 6 gate, then phase 7 step files.
- Needed from the user: nothing for 6/05.
