# 03 — MCP server

**Goal:** The CLI functions are available as MCP tools (validate, calc, check, describe, patch, render, report).

**To do**
- STOP AND ASK before adding the MCP SDK dependency (licence must be MIT/BSD/Apache-2.0/PSF; record it).
- Thin server module calling the same functions as the CLI; no new logic; stdio transport.
- Tests that call each tool in-process.

**Done when:** check clean; tool tests pass; pushed.

**Out of scope:** hosting, authentication (product decision).
