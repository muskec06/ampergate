# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Command line entry point."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any, cast

import typer
import yaml

from ampergate import __version__
from ampergate.calc import calculate, to_json
from ampergate.data import DataPackError, list_packs, load_pack, load_pack_dir
from ampergate.drawing import describe as describe_drawing
from ampergate.drawing import read_agd, write_agd
from ampergate.drawing.model import Drawing
from ampergate.i18n import LANGUAGES, t
from ampergate.layout.compensation import layout_compensation
from ampergate.layout.earthing import layout_earthing
from ampergate.layout.lightning import layout_lightning
from ampergate.layout.panel_front import layout_panel_front
from ampergate.layout.riser import layout_riser
from ampergate.layout.rows import layout_rows
from ampergate.layout.tables import build_tables, layout_tables
from ampergate.render import missing_glyphs, render_dxf, render_pdf, render_pdf_pages, render_svg
from ampergate.render.html import render_report_html
from ampergate.render.xlsx import render_report_xlsx, render_xlsx
from ampergate.report import findings_json, summary_text
from ampergate.report.calcreport import build_report
from ampergate.report.write import fmt_number
from ampergate.rules.builtin import canonical_json, run_checks
from ampergate.rules.profile import ProfileError, list_profiles, load_profile, load_profile_dir
from ampergate.spec import Spec, SpecError, load_spec
from ampergate.spec.edit import Edit, EditError, apply_edits, dump_yaml, element_calc, get, locate, parse_set
from ampergate.spec.load import parse_spec
from ampergate.spec.model import SpecFile

app = typer.Typer(add_completion=False, no_args_is_help=True, help="Electrical documents from a text spec.")


def _version(value: bool) -> None:
    if value:
        typer.echo(f"ampergate {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool, typer.Option("--version", callback=_version, is_eager=True, help="Print the version and exit.")
    ] = False,
) -> None:
    """Electrical documents from a text spec."""


data_app = typer.Typer(no_args_is_help=True, help="Data packs (cable and breaker tables).")
app.add_typer(data_app, name="data")


@data_app.command("list")
def data_list() -> None:
    """List data packs on the search path: name, version, status, folder."""
    packs = list_packs()
    if not packs:
        typer.echo(t("data.none"))
    for name, folder in packs.items():
        try:
            pack = load_pack_dir(folder)
            typer.echo(f"{name}  v{pack.header.version}  {pack.status()}  {folder}")
        except DataPackError as err:
            typer.echo(f"{name}  {t('cli.invalid')}  {err.lines[0]}")


@data_app.command("show")
def data_show(
    name: Annotated[str, typer.Argument(help="Pack name.")],
    lang: Annotated[str, typer.Option("--lang", help="en or tr.")] = "en",
) -> None:
    """Show a pack header and table sizes."""
    _check_lang(lang)
    try:
        pack = load_pack(name)
    except DataPackError as err:
        for line in err.render(lang):
            typer.echo(line, err=True)
        raise typer.Exit(2) from None
    h = pack.header
    typer.echo(f"{h.name} v{h.version} {t(f'pack.status.{pack.status()}', lang)}")
    typer.echo(t("data.source", lang, source=h.source))
    typer.echo(t("data.license", lang, license=h.license))
    sizes = {
        "methods": len(pack.installation_methods),
        "cables": len(pack.cable_types),
        "series": len(pack.breaker_series),
        "devices": len(pack.devices),
        "generators": len(pack.generator_sets),
    }
    typer.echo(t("data.tables", lang, **sizes))


rules_app = typer.Typer(no_args_is_help=True, help="Rule profiles (limits with sources).")
app.add_typer(rules_app, name="rules")
spec_app = typer.Typer(no_args_is_help=True, help="Read and change spec elements by id (for agents).")
app.add_typer(spec_app, name="spec")


@rules_app.command("list")
def rules_list() -> None:
    """List rule profiles on the search path: name, version, status, verified/total rules, folder."""
    profiles = list_profiles()
    if not profiles:
        typer.echo(t("rules.none"))
    for name, folder in profiles.items():
        try:
            prof = load_profile_dir(folder)
            verified, total = prof.counts()
            typer.echo(f"{name}  v{prof.header.version}  {prof.header.status}  {verified}/{total}  {folder}")
        except ProfileError as err:
            typer.echo(f"{name}  {t('cli.invalid')}  {err.lines[0]}")


@rules_app.command("show")
def rules_show(
    name: Annotated[str, typer.Argument(help="Profile name.")],
    lang: Annotated[str, typer.Option("--lang", help="en or tr.")] = "en",
) -> None:
    """Show a profile header and one line per rule: id, limit key, value, verified flag, source."""
    _check_lang(lang)
    try:
        prof = load_profile(name)
    except ProfileError as err:
        for line in err.render(lang):
            typer.echo(line, err=True)
        raise typer.Exit(2) from None
    h = prof.header
    verified, total = prof.counts()
    typer.echo(f"{h.name} v{h.version} {t(f'rules.status.{h.status}', lang)}")
    typer.echo(t("rules.counts", lang, verified=verified, total=total))
    if h.data_pack is not None:
        typer.echo(t("rules.data_pack", lang, name=h.data_pack))
    for r in prof.rules:
        value = "" if r.value is None else f" {fmt_number(r.value)} {r.unit}"
        flag = t("rules.verified" if r.verified else "rules.unverified", lang)
        typer.echo(f"{r.id}  {r.key}{value}  {flag}  {r.source}")
    for m in prof.demand_methods:
        flag = t("rules.verified" if m.verified else "rules.unverified", lang)
        typer.echo(f"{m.id}  demand:{m.method} ({m.kind})  {flag}  {m.source}")


@app.command()
def mcp() -> None:
    """Run the MCP server on stdin/stdout (tools: validate, check, describe_element, patch_spec, ...)."""
    from ampergate.mcp_server import serve

    serve()


@app.command("import-dxf")
def import_dxf(
    dxf: Annotated[Path, typer.Argument(help="DXF file.")],
    out: Annotated[Path, typer.Option("--out", help="JSON file for the imported sheet.")],
) -> None:
    """Read a DXF into an imported sheet (texts, blocks, element ids, embedded spec) as JSON."""
    from ampergate.importer.dxf import read_dxf

    sheet = read_dxf(dxf)
    out.write_text(json.dumps(sheet.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with_ref = sum(t.ref is not None for t in sheet.texts) + sum(i.ref is not None for i in sheet.inserts)
    typer.echo(
        t(
            "cli.imported",
            "en",
            texts=len(sheet.texts),
            blocks=len(sheet.inserts),
            refs=with_ref,
            spec="yes" if sheet.spec_json else "no",
            path=out,
        )
    )


@app.command("extract-dxf")
def extract_dxf(
    dxf: Annotated[Path, typer.Argument(help="DXF file (any source).")],
    out: Annotated[Path, typer.Option("--out", help="JSON file for the extracted items.")],
) -> None:
    """Extract breakers, cables, powers, lengths and blocks from a DXF (rules: importer/extract.yaml)."""
    from ampergate.importer.dxf import read_dxf
    from ampergate.importer.extract import extract

    result = extract(read_dxf(dxf))
    out.write_text(json.dumps(result.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = ", ".join(f"{k} {v}" for k, v in result.counts.items())
    typer.echo(t("cli.extracted", "en", items=len(result.items), counts=counts, path=out))


@app.command("draft-spec")
def draft_spec(
    dxf: Annotated[Path, typer.Argument(help="DXF riser diagram (any source).")],
    out: Annotated[Path, typer.Option("--out", help="Draft spec file (YAML); <name>.sources.json goes next to it.")],
) -> None:
    """Draft a spec from a DXF; every value has a source and confidence; confirm before check."""
    from ampergate.importer.draft import build_draft
    from ampergate.importer.dxf import read_dxf
    from ampergate.importer.extract import extract

    draft = build_draft(extract(read_dxf(dxf)), name=dxf.stem)
    try:
        parse_spec(draft.spec)
    except SpecError as err:
        for line in err.render("en"):
            typer.echo(line, err=True)
        raise typer.Exit(2) from None
    out.write_text(dump_yaml(draft.spec), encoding="utf-8")
    side = out.with_name(out.name.removesuffix(".yaml") + ".sources.json")
    body = draft.model_dump(mode="json", exclude={"spec"})
    side.write_text(json.dumps(body, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = ", ".join(f"{k} {v}" for k, v in draft.counts().items())
    typer.echo(t("cli.drafted", "en", counts=counts, path=out, sources=side))


@app.command()
def audit(
    dxf: Annotated[Path, typer.Argument(help="DXF riser diagram the draft spec came from.")],
    spec: Annotated[Path, typer.Option("--spec", help="Confirmed spec (YAML).")],
    lang: Annotated[str | None, typer.Option("--lang", help="en or tr (default: project.language).")] = None,
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
) -> None:
    """Drawing vs calculation per element: stated breaker, cable and voltage drop against the calculation."""
    from ampergate.importer.diff import audit as audit_rows
    from ampergate.importer.diff import audit_table
    from ampergate.importer.draft import build_draft
    from ampergate.importer.dxf import read_dxf
    from ampergate.importer.extract import extract

    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    _require_confirmed(loaded, language)
    calc_result = calculate(loaded)
    rows = audit_rows(
        build_draft(extract(read_dxf(dxf)), name=dxf.stem).stated, calc_result, run_checks(loaded, calc_result)
    )
    table = audit_table(rows)
    out.mkdir(parents=True, exist_ok=True)
    (out / "audit.json").write_text(
        json.dumps([r.model_dump(mode="json") for r in rows], indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    for n, drawing in enumerate(layout_tables(loaded, table), start=1):
        write_agd(drawing, out / f"audit-{n}.agd.json")
        (out / f"audit-{n}.{language}.svg").write_text(render_svg(drawing, language), encoding="utf-8")
    (out / f"audit.{language}.xlsx").write_bytes(render_xlsx([table], language))
    diffs = sum(r.difference is None or abs(r.difference) > 1e-9 for r in rows)
    typer.echo(t("cli.audited", language, rows=len(rows), diffs=diffs, path=out))


@app.command("fix-plan")
def fix_plan_cmd(spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")]) -> None:
    """Findings with the spec fields their rules read, as JSON; changes nothing."""
    from ampergate.evaluate.fix import fix_plan

    _load(spec)  # validation errors exit 2 like the other commands
    data = yaml.safe_load(spec.read_text(encoding="utf-8"))
    items = [i.model_dump(mode="json") for i in fix_plan(data)]
    typer.echo(json.dumps(items, indent=2, sort_keys=True, ensure_ascii=False))


@app.command("fix-loop")
def fix_loop_cmd(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    set_: Annotated[list[str], typer.Option("--set", help="<id>.<field>=<yaml value>; repeatable.")] = [],  # noqa: B006
    remove: Annotated[list[str], typer.Option("--remove", help="Element id to remove; repeatable.")] = [],  # noqa: B006
) -> None:
    """Apply edits in memory, re-check, print resolved and introduced findings as JSON; writes nothing."""
    from ampergate.evaluate.fix import fix_loop

    lang = _spec_language(spec)
    data = yaml.safe_load(spec.read_text(encoding="utf-8"))
    try:
        edits = [parse_set(x) for x in set_] + [Edit(op="remove", element=x) for x in remove]
        result = fix_loop(data, edits)
    except (EditError, SpecError) as err:
        for line in err.render(lang):
            typer.echo(line, err=True)
        raise typer.Exit(2) from None
    typer.echo(json.dumps(result.model_dump(mode="json"), indent=2, sort_keys=True, ensure_ascii=False))


@spec_app.command("schema")
def spec_schema() -> None:
    """JSON schema of the spec file, for agents that write specs."""
    typer.echo(json.dumps(SpecFile.model_json_schema(), indent=2, sort_keys=True, ensure_ascii=False))


@spec_app.command("describe")
def spec_describe(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    element: Annotated[str, typer.Argument(help="Element id (panel, circuit, room, electrode, lightning, ...).")],
) -> None:
    """One element as JSON: its spec entry, calc results and findings."""
    loaded = _load(spec)
    data = yaml.safe_load(spec.read_text(encoding="utf-8"))
    try:
        path = locate(data, element)
    except EditError as err:
        for line in err.render(loaded.project.language):
            typer.echo(line, err=True)
        raise typer.Exit(2) from None
    result = calculate(loaded)
    findings = [f.model_dump(mode="json") for f in run_checks(loaded, result).findings if f.element_id == element]
    out = {
        "element": element,
        "path": "/".join(str(p) for p in path),
        "spec": get(data, path),
        "calc": element_calc(result, element),
        "findings": findings,
    }
    typer.echo(json.dumps(out, indent=2, sort_keys=True, ensure_ascii=False))


@spec_app.command("patch")
def spec_patch(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="File to write (may be the input file).")],
    set_: Annotated[list[str], typer.Option("--set", help="<id>.<field>=<yaml value>; repeatable.")] = [],  # noqa: B006
    remove: Annotated[list[str], typer.Option("--remove", help="Element id to remove; repeatable.")] = [],  # noqa: B006
) -> None:
    """Change elements by id, validate the result, then write canonical YAML (comments are lost)."""
    lang = _spec_language(spec)
    data = yaml.safe_load(spec.read_text(encoding="utf-8"))
    try:
        edits = [parse_set(x) for x in set_] + [Edit(op="remove", element=x) for x in remove]
        patched, _ = apply_edits(data, edits)
    except (EditError, SpecError) as err:
        for line in err.render(lang):
            typer.echo(line, err=True)
        raise typer.Exit(2) from None
    out.write_text(dump_yaml(patched), encoding="utf-8")
    typer.echo(t("cli.wrote", lang, path=out))


def _require_confirmed(spec: Spec, lang: str) -> None:
    """Imported drafts are not checked until the engineer sets project.import_status: confirmed."""
    if spec.project.import_status == "draft":
        typer.echo(t("err.import_unconfirmed", lang), err=True)
        raise typer.Exit(2)


def _spec_language(path: Path) -> str:
    """project.language of a spec that may not validate; en when it cannot be read."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return "en"
    project = cast(dict[str, object], data).get("project") if isinstance(data, dict) else None
    lang = cast(dict[str, object], project).get("language") if isinstance(project, dict) else None
    return lang if isinstance(lang, str) and lang in LANGUAGES else "en"


def _check_lang(lang: str | None) -> None:
    if lang is not None and lang not in LANGUAGES:
        typer.echo(t("cli.bad_lang", "en", languages=", ".join(LANGUAGES)), err=True)
        raise typer.Exit(2)


def _load(path: Path, lang: str | None = None) -> Spec:
    """Load a spec or exit with code 2, printing one error per line in `lang` (default:
    the spec's project.language, else en)."""
    try:
        return load_spec(path)
    except SpecError as err:
        for line in err.render(lang or _spec_language(path)):
            typer.echo(line, err=True)
        raise typer.Exit(2) from None


LangOption = Annotated[str | None, typer.Option("--lang", help="en or tr (default: project.language).")]


@app.command()
def validate(spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")], lang: LangOption = None) -> None:
    """Validate a spec file and print a one-line summary or the errors."""
    _check_lang(lang)
    loaded = _load(spec, lang)
    typer.echo(
        t("cli.validate.ok", lang or loaded.project.language, panels=len(loaded.panels), circuits=len(loaded.circuits))
    )


@app.command()
def calc(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
    lang: LangOption = None,
) -> None:
    """Calculate loads, demand, currents and phase balance; write calc.json."""
    _check_lang(lang)
    loaded = _load(spec, lang)
    out.mkdir(parents=True, exist_ok=True)
    target = out / "calc.json"
    target.write_text(to_json(calculate(loaded)), encoding="utf-8")
    typer.echo(t("cli.wrote", lang or loaded.project.language, path=target))


@app.command()
def check(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    lang: Annotated[str | None, typer.Option("--lang", help="en or tr (default: project.language).")] = None,
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
) -> None:
    """Run calculations and checks; write findings.json and summary.txt. Exit 0 ok, 1 errors, 2 could not run."""
    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    _require_confirmed(loaded, language)
    calc_result = calculate(loaded)
    report = run_checks(loaded, calc_result)
    out.mkdir(parents=True, exist_ok=True)
    (out / "calc.json").write_text(to_json(calc_result), encoding="utf-8")
    (out / "findings.json").write_text(findings_json(report), encoding="utf-8")
    summary = summary_text(report, language)
    (out / "summary.txt").write_text(summary, encoding="utf-8")
    typer.echo(summary, nl=False)
    raise typer.Exit(report.exit_code())


@app.command()
def describe(
    drawing: Annotated[Path, typer.Argument(help="Drawing file (.agd.json).")],
    spec: Annotated[Path | None, typer.Option("--spec", help="Spec file; list drawing refs not found in it.")] = None,
) -> None:
    """Describe an AGD drawing in at most 40 lines."""
    try:
        loaded = read_agd(drawing)
    except (OSError, ValueError) as err:
        typer.echo(f"{drawing}: {str(err).splitlines()[0]}", err=True)
        raise typer.Exit(2) from None
    ids: set[str] | None = None
    if spec is not None:
        s = _load(spec)
        ids = (
            {p.id for p in s.panels}
            | {c.id for c in s.circuits}
            | {e.id for e in s.earthing.electrodes}
            | ({s.generator.id} if s.generator else set())
        )
        if s.substation is not None:
            ids |= {s.substation.id, s.substation.transformer.id, *(c.id for c in s.substation.mv_cells)}
        if s.lightning is not None:
            ids.add("lightning")
    typer.echo(describe_drawing(loaded, ids), nl=False)


@app.command()
def render(
    drawing: Annotated[Path, typer.Argument(help="Drawing file (.agd.json).")],
    fmt: Annotated[str, typer.Option("--format", help="Output format: svg, dxf or pdf.")] = "svg",
    lang: Annotated[str, typer.Option("--lang", help="en or tr.")] = "en",
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
) -> None:
    """Render an AGD drawing; writes <name>.<lang>.<format>."""
    if fmt not in ("svg", "dxf", "pdf"):
        typer.echo(t("cli.bad_format"), err=True)
        raise typer.Exit(2)
    _check_lang(lang)
    try:
        loaded = read_agd(drawing)
    except (OSError, ValueError) as err:
        typer.echo(f"{drawing}: {str(err).splitlines()[0]}", err=True)
        raise typer.Exit(2) from None
    out.mkdir(parents=True, exist_ok=True)
    stem = drawing.name.removesuffix(".json").removesuffix(".agd")
    target = out / f"{stem}.{lang}.{fmt}"
    if fmt == "pdf":
        target.write_bytes(render_pdf(loaded, lang))
        _warn_glyphs([loaded], lang, lang)
    else:
        text = render_svg(loaded, lang) if fmt == "svg" else render_dxf(loaded, lang)
        target.write_text(text, encoding="utf-8")
    typer.echo(t("cli.wrote", lang, path=target))


@app.command()
def riser(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
    lang: LangOption = None,
) -> None:
    """Lay out the riser diagram; write riser.agd.json, SVG previews and DXF (en, tr)."""
    _check_lang(lang)
    loaded = _load(spec, lang)
    drawing = layout_riser(loaded, calculate(loaded))
    out.mkdir(parents=True, exist_ok=True)
    write_agd(drawing, out / "riser.agd.json")
    spec_json = canonical_json(loaded)
    for lang in LANGUAGES:
        (out / f"riser.{lang}.svg").write_text(render_svg(drawing, lang), encoding="utf-8")
        (out / f"riser.{lang}.dxf").write_text(render_dxf(drawing, lang, spec_json=spec_json), encoding="utf-8")
    typer.echo(t("cli.wrote", lang or loaded.project.language, path=out / "riser.agd.json"))


@app.command()
def compensation(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
    lang: LangOption = None,
) -> None:
    """Compensation panel diagram; write compensation.agd.json, SVG and DXF (en, tr)."""
    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    drawing = layout_compensation(loaded, calculate(loaded))
    if drawing is None:
        typer.echo(t("cli.no_compensation", language))
        raise typer.Exit(1)
    out.mkdir(parents=True, exist_ok=True)
    write_agd(drawing, out / "compensation.agd.json")
    spec_json = canonical_json(loaded)
    for code in LANGUAGES:
        (out / f"compensation.{code}.svg").write_text(render_svg(drawing, code), encoding="utf-8")
        (out / f"compensation.{code}.dxf").write_text(render_dxf(drawing, code, spec_json=spec_json), encoding="utf-8")
    typer.echo(t("cli.wrote", language, path=out / "compensation.agd.json"))


@app.command()
def earthing(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
    lang: LangOption = None,
) -> None:
    """Earthing scheme; write earthing.agd.json, SVG and DXF (en, tr)."""
    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    drawing = layout_earthing(loaded, calculate(loaded))
    if drawing is None:
        typer.echo(t("cli.no_earthing", language))
        raise typer.Exit(1)
    out.mkdir(parents=True, exist_ok=True)
    write_agd(drawing, out / "earthing.agd.json")
    spec_json = canonical_json(loaded)
    for code in LANGUAGES:
        (out / f"earthing.{code}.svg").write_text(render_svg(drawing, code), encoding="utf-8")
        (out / f"earthing.{code}.dxf").write_text(render_dxf(drawing, code, spec_json=spec_json), encoding="utf-8")
    typer.echo(t("cli.wrote", language, path=out / "earthing.agd.json"))


@app.command()
def lightning(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
    lang: LangOption = None,
) -> None:
    """Lightning protection scheme; write lightning.agd.json, SVG and DXF (en, tr)."""
    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    drawing = layout_lightning(loaded, calculate(loaded))
    if drawing is None:
        typer.echo(t("cli.no_lightning", language))
        raise typer.Exit(1)
    out.mkdir(parents=True, exist_ok=True)
    write_agd(drawing, out / "lightning.agd.json")
    spec_json = canonical_json(loaded)
    for code in LANGUAGES:
        (out / f"lightning.{code}.svg").write_text(render_svg(drawing, code), encoding="utf-8")
        (out / f"lightning.{code}.dxf").write_text(render_dxf(drawing, code, spec_json=spec_json), encoding="utf-8")
    typer.echo(t("cli.wrote", language, path=out / "lightning.agd.json"))


@app.command()
def panels(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
    lang: LangOption = None,
) -> None:
    """Panel front views; write panel-<id>.agd.json, SVG and DXF (en, tr) per panel."""
    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    result = calculate(loaded)
    pack = load_pack(loaded.project.data_pack) if loaded.project.data_pack is not None else None
    rows = layout_rows(loaded, result, pack)
    if pack is None or not rows:
        typer.echo(t("cli.no_panel_front", language))
        raise typer.Exit(1)
    out.mkdir(parents=True, exist_ok=True)
    spec_json = canonical_json(loaded)
    for pid, panel_rows in rows.items():
        drawing = layout_panel_front(loaded, result, pack, panel_rows)
        write_agd(drawing, out / f"panel-{pid}.agd.json")
        for code in LANGUAGES:
            (out / f"panel-{pid}.{code}.svg").write_text(render_svg(drawing, code), encoding="utf-8")
            dxf = render_dxf(drawing, code, spec_json=spec_json)
            (out / f"panel-{pid}.{code}.dxf").write_text(dxf, encoding="utf-8")
    typer.echo(t("cli.wrote", language, path=out))


@app.command("main-panel")
def main_panel(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
    lang: LangOption = None,
) -> None:
    """Main panel pre-design front view from catalogue devices; main-panel.agd.json, SVG and DXF (en, tr)."""
    from ampergate.layout.main_panel import layout_main_panel

    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    drawing = layout_main_panel(loaded, calculate(loaded))
    if drawing is None:
        typer.echo(t("cli.no_main_panel", language))
        raise typer.Exit(1)
    out.mkdir(parents=True, exist_ok=True)
    spec_json = canonical_json(loaded)
    write_agd(drawing, out / "main-panel.agd.json")
    for code in LANGUAGES:
        (out / f"main-panel.{code}.svg").write_text(render_svg(drawing, code), encoding="utf-8")
        (out / f"main-panel.{code}.dxf").write_text(render_dxf(drawing, code, spec_json=spec_json), encoding="utf-8")
    typer.echo(t("cli.wrote", language, path=out / "main-panel.agd.json"))


@app.command("generator-diagram")
def generator_diagram(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
    lang: LangOption = None,
) -> None:
    """Standby supply single-line diagram; generator-sld.agd.json, SVG and DXF (en, tr)."""
    from ampergate.layout.generator_sld import layout_generator_sld

    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    drawing = layout_generator_sld(loaded, calculate(loaded))
    if drawing is None:
        typer.echo(t("cli.no_generator", language))
        raise typer.Exit(1)
    out.mkdir(parents=True, exist_ok=True)
    spec_json = canonical_json(loaded)
    write_agd(drawing, out / "generator-sld.agd.json")
    for code in LANGUAGES:
        (out / f"generator-sld.{code}.svg").write_text(render_svg(drawing, code), encoding="utf-8")
        (out / f"generator-sld.{code}.dxf").write_text(render_dxf(drawing, code, spec_json=spec_json), encoding="utf-8")
    typer.echo(t("cli.wrote", language, path=out / "generator-sld.agd.json"))


@app.command("substation-diagram")
def substation_diagram(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
    lang: LangOption = None,
) -> None:
    """MV/LV substation single-line diagram; substation-sld.agd.json, SVG and DXF (en, tr)."""
    from ampergate.layout.substation_sld import layout_substation_sld

    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    drawing = layout_substation_sld(loaded, calculate(loaded))
    if drawing is None:
        typer.echo(t("cli.no_substation", language))
        raise typer.Exit(1)
    out.mkdir(parents=True, exist_ok=True)
    spec_json = canonical_json(loaded)
    write_agd(drawing, out / "substation-sld.agd.json")
    for code in LANGUAGES:
        (out / f"substation-sld.{code}.svg").write_text(render_svg(drawing, code), encoding="utf-8")
        (out / f"substation-sld.{code}.dxf").write_text(
            render_dxf(drawing, code, spec_json=spec_json), encoding="utf-8"
        )
    typer.echo(t("cli.wrote", language, path=out / "substation-sld.agd.json"))


def _warn_glyphs(drawings: list[Drawing], code: str, language: str) -> None:
    missing = missing_glyphs(drawings, code)
    if missing:
        typer.echo(t("cli.pdf_missing_glyphs", language, chars=" ".join(missing)), err=True)


def _clear_old_set(out: Path) -> None:
    """Remove the files of the set written here before, so old sheets do not mix with the new ones.
    Only files named in the folder's own set.json with an unchanged sha256; anything else stays."""
    import hashlib

    try:
        old = cast(dict[str, Any], json.loads((out / "set.json").read_text(encoding="utf-8")))
        entries = [*old["pdf"], *(f for s in old["sheets"] for f in s["files"])]
        named = [(str(e["file"]), str(e["sha256"])) for e in entries]
    except (OSError, ValueError, KeyError, TypeError):
        return
    for name, sha in named:
        path = out / name
        if Path(name).name != name or not path.is_file():
            continue
        if hashlib.sha256(path.read_bytes()).hexdigest() == sha:
            path.unlink()


@app.command("project-set")
def project_set(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out/set"),
    lang: LangOption = None,
) -> None:
    """Numbered project set: cover with register, every drawing as AGD, SVG and DXF (en, tr), one set PDF per
    language (or only --lang) with bookmarks, set.json with sha256 per file."""
    import hashlib

    from ampergate.drawing.model import TextContent
    from ampergate.layout.sheetset import build_set
    from ampergate.render.pdf import text_of

    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    sheets = build_set(loaded, calculate(loaded))
    out.mkdir(parents=True, exist_ok=True)
    _clear_old_set(out)
    spec_json = canonical_json(loaded)

    def digest(name: str) -> dict[str, str]:
        return {"file": name, "sha256": hashlib.sha256((out / name).read_bytes()).hexdigest()}

    manifest: list[dict[str, object]] = []
    for s in sheets:
        stem = f"{s.number}-{s.key}"
        write_agd(s.drawing, out / f"{stem}.agd.json")
        names = [f"{stem}.agd.json"]
        for code in LANGUAGES:
            (out / f"{stem}.{code}.svg").write_text(render_svg(s.drawing, code), encoding="utf-8")
            dxf = render_dxf(s.drawing, code, spec_json=spec_json)
            (out / f"{stem}.{code}.dxf").write_text(dxf, encoding="utf-8")
            names += [f"{stem}.{code}.svg", f"{stem}.{code}.dxf"]
        manifest.append(
            {
                "number": s.number,
                "key": s.key,
                "size_mm": [s.drawing.sheet.width, s.drawing.sheet.height],
                "files": [digest(x) for x in names],
            }
        )
    pdfs: list[dict[str, str]] = []
    for code in [lang] if lang else LANGUAGES:
        outline = [
            f"{s.number} {text_of(s.drawing.sheet.title.get('drawing', TextContent(literal=s.key)), code)}"
            for s in sheets
        ]
        (out / f"set.{code}.pdf").write_bytes(render_pdf_pages([s.drawing for s in sheets], code, outline))
        pdfs.append(digest(f"set.{code}.pdf"))
        _warn_glyphs([s.drawing for s in sheets], code, language)
    doc = {
        "project": loaded.project.name,
        "spec_hash": sheets[0].drawing.spec_hash,
        "pdf": pdfs,
        "sheets": manifest,
    }
    (out / "set.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    typer.echo(t("cli.wrote_set", language, n=len(sheets), path=out))


@app.command("weak-current")
def weak_current_cmd(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
    lang: LangOption = None,
) -> None:
    """Weak-current riser diagram per system; wc-<system>.agd.json, SVG and DXF (en, tr)."""
    from ampergate.layout.weak_riser import layout_weak_riser

    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    if not loaded.weak_current:
        typer.echo(t("cli.no_weak_current", language))
        raise typer.Exit(1)
    calc = calculate(loaded)
    out.mkdir(parents=True, exist_ok=True)
    spec_json = canonical_json(loaded)
    for ws in loaded.weak_current:
        drawing = layout_weak_riser(loaded, calc, ws.id)
        assert drawing is not None
        write_agd(drawing, out / f"wc-{ws.id}.agd.json")
        for code in LANGUAGES:
            (out / f"wc-{ws.id}.{code}.svg").write_text(render_svg(drawing, code), encoding="utf-8")
            dxf = render_dxf(drawing, code, spec_json=spec_json)
            (out / f"wc-{ws.id}.{code}.dxf").write_text(dxf, encoding="utf-8")
        typer.echo(t("cli.wrote", language, path=out / f"wc-{ws.id}.agd.json"))


@app.command("plumbing")
def plumbing_cmd(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
    lang: LangOption = None,
) -> None:
    """Plumbing riser diagram per riser; pl-<riser>.agd.json, SVG and DXF (en, tr)."""
    from ampergate.layout.plumbing_riser import layout_plumbing_riser

    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    calc = calculate(loaded)
    if not calc.plumbing:
        typer.echo(t("cli.no_plumbing", language))
        raise typer.Exit(1)
    out.mkdir(parents=True, exist_ok=True)
    spec_json = canonical_json(loaded)
    for r in calc.plumbing:
        drawing = layout_plumbing_riser(loaded, calc, r.id)
        assert drawing is not None
        write_agd(drawing, out / f"pl-{r.id}.agd.json")
        for code in LANGUAGES:
            (out / f"pl-{r.id}.{code}.svg").write_text(render_svg(drawing, code), encoding="utf-8")
            dxf = render_dxf(drawing, code, spec_json=spec_json)
            (out / f"pl-{r.id}.{code}.dxf").write_text(dxf, encoding="utf-8")
        typer.echo(t("cli.wrote", language, path=out / f"pl-{r.id}.agd.json"))


@app.command()
def report(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    lang: Annotated[str | None, typer.Option("--lang", help="en or tr (default: project.language).")] = None,
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
) -> None:
    """Calculation report: cover, findings, every table and sources, as HTML and XLSX."""
    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    data = build_report(loaded, calculate(loaded))
    out.mkdir(parents=True, exist_ok=True)
    (out / f"report.{language}.html").write_text(render_report_html(data, language), encoding="utf-8")
    target = out / f"report.{language}.xlsx"
    target.write_bytes(render_report_xlsx(data, language))
    typer.echo(t("cli.wrote", language, path=out / f"report.{language}.html"))


@app.command()
def tables(
    spec: Annotated[Path, typer.Argument(help="Spec file (YAML).")],
    lang: Annotated[str | None, typer.Option("--lang", help="en or tr (default: project.language).")] = None,
    out: Annotated[Path, typer.Option("--out", help="Output folder.")] = Path("out"),
) -> None:
    """Load schedule and voltage-drop tables: AGD, SVG, DXF per page and one XLSX."""
    _check_lang(lang)
    loaded = _load(spec, lang)
    language = lang or loaded.project.language
    data = build_tables(loaded, calculate(loaded))
    out.mkdir(parents=True, exist_ok=True)
    spec_json = canonical_json(loaded)
    for table in data:
        for n, drawing in enumerate(layout_tables(loaded, table), start=1):
            stem = f"{table.name.replace('_', '-')}-{n}"
            write_agd(drawing, out / f"{stem}.agd.json")
            (out / f"{stem}.{language}.svg").write_text(render_svg(drawing, language), encoding="utf-8")
            dxf = render_dxf(drawing, language, spec_json=spec_json)
            (out / f"{stem}.{language}.dxf").write_text(dxf, encoding="utf-8")
    target = out / f"tables.{language}.xlsx"
    target.write_bytes(render_xlsx(data, language))
    typer.echo(t("cli.wrote", language, path=target))
