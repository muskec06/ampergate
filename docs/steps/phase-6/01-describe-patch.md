# 01 — Describe and patch the spec by element id

**Goal:** An agent can read one element and change it without rewriting the whole spec.

**To do**
- CLI `spec describe <spec> <id>`: the element's spec entry, its calc results and findings (text and JSON).
- CLI `spec patch <spec> --set <id>.<field>=<value> | --remove <id>` with the same patch operations as eval/seeded (set, remove, append), validated before the file is written; the YAML keeps comments where possible (or writes canonical YAML; record the choice).
- Errors through i18n; tests with every patch kind.

**Done when:** check clean; round-trip tests pass; pushed.

**Out of scope:** natural language (02), MCP (03).
