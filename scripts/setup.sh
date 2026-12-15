#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
# Idempotent session setup. Short output; full log in /tmp/setup.log.
set -uo pipefail
cd "$(dirname "$0")/.."
# Quiet a uv deprecation warning in some containers.
if [ -n "${UV_NATIVE_TLS:-}" ]; then export UV_SYSTEM_CERTS="$UV_NATIVE_TLS"; unset UV_NATIVE_TLS; fi
LOG=/tmp/setup.log
# Commits are authored as the owner so they count on the GitHub contributors list (D-021).
git config user.name "Mustafa Keceli"
git config user.email "52907382+muskec06@users.noreply.github.com"
: > "$LOG"
if ! command -v uv >/dev/null 2>&1; then
  echo "setup: uv missing (install: https://docs.astral.sh/uv/)"; echo "setup: FAIL"; exit 1
fi
if uv sync >>"$LOG" 2>&1; then echo "setup: uv sync ok ($(uv run python --version 2>&1))"
else echo "setup: uv sync failed, see $LOG"; tail -5 "$LOG"; echo "setup: FAIL"; exit 1; fi
if command -v gh >/dev/null 2>&1; then echo "setup: gh found (CI status: gh run list --limit 1)"
else echo "setup: gh not found (CI status cannot be read here)"; fi
echo "setup: OK"
