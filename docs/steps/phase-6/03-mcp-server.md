# 03 — MCP server

**Goal:** The CLI functions are available as MCP tools (validate, calc, check, describe, patch, render, report).

**To do**
- No SDK dependency: a minimal stdio JSON-RPC server in the standard library (D-059); adding the MCP SDK later would need its licence and transitive licences recorded.
- Thin server module calling the same functions as the CLI; no new logic; stdio transport.
- Tests that call each tool in-process.

**Done when:** check clean; tool tests pass; pushed.

**Out of scope:** hosting, authentication (product decision).
