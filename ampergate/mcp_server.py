# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Minimal MCP server over stdio (phase 6 step 03, D-059): newline-delimited JSON-RPC 2.0 with
initialize, ping, tools/list and tools/call. Standard library only; each tool calls the same
functions as the CLI and adds no logic of its own.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import IO, Any, cast

import yaml

from ampergate import __version__
from ampergate.calc import calculate
from ampergate.i18n import t
from ampergate.i18n.errors import AgError
from ampergate.layout.tables import build_tables
from ampergate.render.html import render_report_html
from ampergate.render.xlsx import render_report_xlsx, render_xlsx
from ampergate.report.calcreport import build_report
from ampergate.report.write import findings_json, summary_text
from ampergate.rules.builtin import run_checks
from ampergate.spec import load_spec
from ampergate.spec.edit import Edit, apply_edits, dump_yaml, element_calc, get, locate, parse_set
from ampergate.spec.model import SpecFile

PROTOCOL_VERSION = "2025-06-18"
SPEC_ARG = {"spec_path": {"type": "string", "description": "Path of the spec YAML file."}}
LANG_ARG = {"lang": {"type": "string", "enum": ["en", "tr"], "description": "Output language (default en)."}}


def _schema(props: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {"type": "object", "properties": props, "required": required, "additionalProperties": False}


def _validate(args: dict[str, Any]) -> str:
    spec = load_spec(Path(args["spec_path"]))
    return f"ok: {len(spec.panels)} panels, {len(spec.circuits)} circuits"


def _check(args: dict[str, Any]) -> str:
    spec = load_spec(Path(args["spec_path"]))
    if spec.project.import_status == "draft":
        raise ValueError(t("err.import_unconfirmed", args.get("lang", "en")))
    report = run_checks(spec, calculate(spec))
    if args.get("format") == "json":
        return findings_json(report)
    return summary_text(report, args.get("lang", "en"))


def _describe(args: dict[str, Any]) -> str:
    path = Path(args["spec_path"])
    spec = load_spec(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    element = str(args["element"])
    where = locate(data, element)
    calc = calculate(spec)
    out = {
        "element": element,
        "path": "/".join(str(p) for p in where),
        "spec": get(data, where),
        "calc": element_calc(calc, element),
        "findings": [f.model_dump(mode="json") for f in run_checks(spec, calc).findings if f.element_id == element],
    }
    return json.dumps(out, indent=2, sort_keys=True, ensure_ascii=False)


def _patch(args: dict[str, Any]) -> str:
    path = Path(args["spec_path"])
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    edits = [parse_set(str(x)) for x in args.get("set", [])]
    edits += [Edit(op="remove", element=str(x)) for x in args.get("remove", [])]
    patched, _ = apply_edits(data, edits)
    out = Path(args["out_path"])
    out.write_text(dump_yaml(patched), encoding="utf-8")
    return f"wrote {out}"


def _fix_plan(args: dict[str, Any]) -> str:
    from ampergate.evaluate.fix import fix_plan

    path = Path(args["spec_path"])
    load_spec(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return json.dumps([i.model_dump(mode="json") for i in fix_plan(data)], indent=2, sort_keys=True, ensure_ascii=False)


def _schema_tool(_args: dict[str, Any]) -> str:
    return json.dumps(SpecFile.model_json_schema(), indent=2, sort_keys=True, ensure_ascii=False)


def _report(args: dict[str, Any]) -> str:
    spec = load_spec(Path(args["spec_path"]))
    lang = args.get("lang", spec.project.language)
    out = Path(args["out_dir"])
    out.mkdir(parents=True, exist_ok=True)
    calc = calculate(spec)
    report = build_report(spec, calc)
    (out / f"report.{lang}.html").write_text(render_report_html(report, lang), encoding="utf-8")
    (out / f"report.{lang}.xlsx").write_bytes(render_report_xlsx(report, lang))
    (out / f"tables.{lang}.xlsx").write_bytes(render_xlsx(build_tables(spec, calc), lang))
    return f"wrote {out}/report.{lang}.html, report.{lang}.xlsx, tables.{lang}.xlsx"


Tool = tuple[str, dict[str, Any], Callable[[dict[str, Any]], str]]
TOOLS: dict[str, Tool] = {
    "validate": (
        "Validate a spec file; returns ok or one error per line.",
        _schema(SPEC_ARG, ["spec_path"]),
        _validate,
    ),
    "check": (
        "Calculate and check a spec; returns the findings summary (or findings JSON with format=json).",
        _schema({**SPEC_ARG, **LANG_ARG, "format": {"type": "string", "enum": ["text", "json"]}}, ["spec_path"]),
        _check,
    ),
    "describe_element": (
        "One spec element by id as JSON: spec entry, calc results, findings.",
        _schema({**SPEC_ARG, "element": {"type": "string"}}, ["spec_path", "element"]),
        _describe,
    ),
    "patch_spec": (
        "Change elements by id (set '<id>.<field>=<yaml value>', remove '<id>'), validate, write canonical YAML.",
        _schema(
            {
                **SPEC_ARG,
                "out_path": {"type": "string"},
                "set": {"type": "array", "items": {"type": "string"}},
                "remove": {"type": "array", "items": {"type": "string"}},
            },
            ["spec_path", "out_path"],
        ),
        _patch,
    ),
    "fix_plan": (
        "Findings with the spec fields their rules read (candidates for patch_spec); changes nothing.",
        _schema(SPEC_ARG, ["spec_path"]),
        _fix_plan,
    ),
    "spec_schema": ("JSON schema of the spec file.", _schema({}, []), _schema_tool),
    "write_report": (
        "Write the calculation report (HTML, XLSX) and the tables workbook into a folder.",
        _schema({**SPEC_ARG, **LANG_ARG, "out_dir": {"type": "string"}}, ["spec_path", "out_dir"]),
        _report,
    ),
}


def handle(request: dict[str, Any]) -> dict[str, Any] | None:
    """The response to one JSON-RPC message, or None for a notification."""
    method = request.get("method")
    rid = request.get("id")
    if rid is None:
        return None
    params = cast(dict[str, Any], request.get("params") or {})
    if method == "initialize":
        result: dict[str, Any] = {
            "protocolVersion": params.get("protocolVersion", PROTOCOL_VERSION),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "ampergate", "version": __version__},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {
            "tools": [
                {"name": name, "description": desc, "inputSchema": schema} for name, (desc, schema, _) in TOOLS.items()
            ]
        }
    elif method == "tools/call":
        name = params.get("name")
        if name not in TOOLS:
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": f"unknown tool: {name}"}}
        args = cast(dict[str, Any], params.get("arguments") or {})
        try:
            text, is_error = TOOLS[name][2](args), False
        except AgError as err:
            text, is_error = "\n".join(err.lines), True
        except (OSError, KeyError, ValueError, yaml.YAMLError) as err:
            text, is_error = f"{type(err).__name__}: {err}", True
        result = {"content": [{"type": "text", "text": text}], "isError": is_error}
    else:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def serve(stdin: IO[str] = sys.stdin, stdout: IO[str] = sys.stdout) -> None:
    """Read one JSON-RPC message per line until end of input."""
    for line in stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            response: dict[str, Any] | None = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "parse error"},
            }
        else:
            response = handle(cast(dict[str, Any], message)) if isinstance(message, dict) else None
        if response is not None:
            stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            stdout.flush()
