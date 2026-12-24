# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""MCP server: protocol messages and every tool, in process."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

from ampergate.mcp_server import TOOLS, handle, serve

EXAMPLE = str(Path(__file__).parent.parent / "examples" / "apartment-block.yaml")


def call(name: str, **args: Any) -> dict[str, Any]:
    res = handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})
    assert res is not None
    return res["result"]


def test_protocol() -> None:
    init = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}})
    assert init is not None and init["result"]["protocolVersion"] == "2025-03-26"
    assert handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    tools = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert tools is not None and [t["name"] for t in tools["result"]["tools"]] == list(TOOLS)
    unknown = handle({"jsonrpc": "2.0", "id": 3, "method": "nope"})
    assert unknown is not None and unknown["error"]["code"] == -32601


def test_tools(tmp_path: Path) -> None:
    assert call("validate", spec_path=EXAMPLE)["content"][0]["text"].startswith("ok: 13 panels")
    text = call("check", spec_path=EXAMPLE, format="json")["content"][0]["text"]
    assert "AG-BAL-001" in text
    described = json.loads(call("describe_element", spec_path=EXAMPLE, element="lightning")["content"][0]["text"])
    assert described["calc"]["lightning"]["required_down"] == 5
    out = tmp_path / "p.yaml"
    res = call("patch_spec", spec_path=EXAMPLE, out_path=str(out), set=["lightning.down_conductors=3"])
    assert not res["isError"] and out.is_file()
    assert "AG-LPS-001" in call("check", spec_path=str(out))["content"][0]["text"]
    plan = json.loads(call("fix_plan", spec_path=str(out))["content"][0]["text"])
    assert "lightning.down_conductors" in [c["target"] for i in plan for c in i["candidates"]]
    assert "properties" in json.loads(call("spec_schema")["content"][0]["text"])
    res = call("write_report", spec_path=EXAMPLE, out_dir=str(tmp_path / "r"), lang="en")
    assert not res["isError"] and (tmp_path / "r" / "report.en.html").is_file()


def test_errors_are_tool_results() -> None:
    res = call("describe_element", spec_path=EXAMPLE, element="nope")
    assert res["isError"] and "no spec element" in res["content"][0]["text"]
    res = call("validate", spec_path="/nonexistent.yaml")
    assert res["isError"]


def test_serve_lines() -> None:
    stdin = io.StringIO('{"jsonrpc":"2.0","id":1,"method":"ping"}\nnot json\n')
    stdout = io.StringIO()
    serve(stdin, stdout)
    lines = [json.loads(x) for x in stdout.getvalue().splitlines()]
    assert lines[0] == {"jsonrpc": "2.0", "id": 1, "result": {}}
    assert lines[1]["error"]["code"] == -32700


def test_cli_subprocess() -> None:
    import subprocess
    import sys

    call_validate = {"name": "validate", "arguments": {"spec_path": EXAMPLE}}
    msgs: list[dict[str, Any]] = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": call_validate,
        },
    ]
    proc = subprocess.run(
        [sys.executable, "-m", "ampergate", "mcp"],
        input="".join(json.dumps(m) + "\n" for m in msgs),
        capture_output=True,
        text=True,
        check=True,
    )
    lines = [json.loads(x) for x in proc.stdout.splitlines()]
    assert [x["id"] for x in lines] == [1, 2]
    assert lines[1]["result"]["content"][0]["text"].startswith("ok")
