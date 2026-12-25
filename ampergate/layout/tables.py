# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Load schedule and voltage-drop tables: rows from calc results, columns from tables.yaml.

`build_tables` gives language-independent table data (numbers stay numbers, texts are
literals or i18n keys); `layout_tables` turns one table into AGD sheets with repeated headers.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict

from ampergate.calc.load import CalcResult
from ampergate.calc.shortcircuit import MIN_SOURCE, SEL_SOURCE
from ampergate.data import load_pack
from ampergate.drawing.model import Column, Drawing, Table, TextContent
from ampergate.layout.parts import Canvas, Label, finish, key_label, wrapped
from ampergate.layout.template import Template, block_height, fit_sheet, load_template
from ampergate.spec.model import Spec

Cell = float | str | TextContent | None
Format = Literal["text", "int", "1f", "2f"]


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ColumnDef(_M):
    field: str
    header: str
    width: float
    format: Format


class TableDef(_M):
    title: str
    columns: list[ColumnDef]


class Page(_M):
    margin: float
    row_height: float
    text_height: float
    title_height: float
    note_line: float
    note_height: float
    min_note_w: float
    frame_inset: float
    block_gap: float
    column_gap: float
    max_sheet_w: float
    small_rows: int


class TablesConfig(_M):
    page: Page
    tables: dict[str, TableDef]


class TableData(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, arbitrary_types_allowed=True)
    name: str
    definition: TableDef
    rows: list[dict[str, Cell]]
    notes: list[TextContent]
    strong: list[int] = []
    """Rows set in bold, e.g. panels above their circuits."""


@cache
def config() -> TablesConfig:
    text = files("ampergate.layout").joinpath("tables.yaml").read_text(encoding="utf-8")
    return TablesConfig.model_validate(cast(object, yaml.safe_load(text)))


def _calc_notes(spec: Spec, calc: CalcResult, vd: bool) -> list[TextContent]:
    notes = [TextContent(key="table.note.draft")]
    sel = calc.selection
    if sel is not None:
        notes.append(TextContent(key=f"table.note.pack.{sel.pack_status}", args={"name": sel.pack}))
    if vd and calc.voltage_drop is not None and not calc.voltage_drop.formula_verified:
        notes.append(
            TextContent(key="table.note.formula_unverified", args={"source": calc.voltage_drop.formula_source})
        )
    limits = spec.limits.voltage_drop_pct if vd else {}
    if any(not lim.verified for lim in limits.values()):
        notes.append(TextContent(key="table.note.limits_unverified"))
    rules = sorted({pr.demand_rule for pr in calc.panels.values() if pr.demand_rule is not None})
    by_id = {m.id: m for m in spec.demand_methods.values()}
    unverified = [r for r in rules if not by_id[r].verified]
    if not vd and unverified:
        notes.append(TextContent(key="table.note.demand_unverified", args={"rules": ", ".join(unverified)}))
    return notes


def _panel_rows(spec: Spec, rows: list[dict[str, Cell]]) -> list[int]:
    ids = {p.id for p in spec.panels}
    return [n for n, row in enumerate(rows) if row["id"] in ids]


def _kind(kind: str) -> TextContent:
    return TextContent(key=f"kind.{kind}")


def build_tables(spec: Spec, calc: CalcResult) -> list[TableData]:
    """Load schedule (one row per panel, then its circuits) and voltage-drop table."""
    cfg = config()
    sel = calc.selection.items if calc.selection is not None else {}

    def breaker(eid: str) -> str | None:
        s = sel.get(eid)
        return f"{s.breaker.series} {s.breaker.rated_a:g} A" if s is not None and s.breaker is not None else None

    def cable(eid: str) -> str | None:
        s = sel.get(eid)
        return f"{s.cable.type} {s.cable.mm2:g} mm²" if s is not None and s.cable is not None else None

    load: list[dict[str, Cell]] = []
    for p in spec.panels:
        pr = calc.panels[p.id]
        load.append(
            {
                "id": p.id,
                "name": p.name,
                "phase": pr.phase or "L123",
                "installed_w": pr.installed_w,
                "demand_w": pr.demand_w,
                "power_factor": pr.power_factor,
                "current_a": pr.current_a,
                "breaker": breaker(p.id),
                "cable": cable(p.id),
            }
        )
        for c in p.circuits:
            cr = calc.circuits[c.id]
            load.append(
                {
                    "id": c.id,
                    "name": _kind(c.kind),
                    "phase": cr.phase,
                    "installed_w": cr.installed_w,
                    "demand_w": None,
                    "power_factor": cr.power_factor,
                    "current_a": cr.current_a,
                    "breaker": breaker(c.id),
                    "cable": cable(c.id),
                }
            )
    tables = [
        TableData(
            name="load_schedule",
            definition=cfg.tables["load_schedule"],
            rows=load,
            notes=_calc_notes(spec, calc, False),
            strong=_panel_rows(spec, load),
        )
    ]
    vd = calc.voltage_drop
    if vd is not None:
        kinds = {p.id: "feeder" for p in spec.panels} | {c.id: c.kind for c in spec.circuits}
        limits = spec.limits.voltage_drop_pct
        rows: list[dict[str, Cell]] = []
        for item in vd.items.values():
            kind = kinds[item.id]
            lim = limits.get(kind) or (limits.get("final") if kind != "feeder" else None)  # pyright: ignore[reportArgumentType, reportCallIssue]
            rows.append(
                {
                    "id": item.id,
                    "length_m": item.length_m,
                    "cable": cable(item.id),
                    "current_a": item.current_a,
                    "power_factor": item.power_factor,
                    "drop_v": item.drop_v,
                    "drop_pct": item.drop_pct,
                    "cumulative_pct": item.cumulative_pct,
                    "limit_pct": None
                    if lim is None
                    else TextContent(key=f"table.limit.{lim.scope}", args={"value": f"{lim.value:g}"}),
                }
            )
        tables.append(
            TableData(
                name="voltage_drop",
                definition=cfg.tables["voltage_drop"],
                rows=rows,
                notes=_calc_notes(spec, calc, True),
                strong=_panel_rows(spec, rows),
            )
        )
    comp = calc.compensation
    if comp is not None:
        steps = " + ".join(f"{v / 1000:g}" for v in comp.steps_var) + " kvar" if comp.steps_var else None
        row: dict[str, Cell] = {
            "id": comp.panel,
            "active_w": comp.active_w,
            "reactive_var": comp.reactive_var,
            "power_factor": comp.power_factor,
            "target": comp.target_power_factor,
            "required_var": comp.required_var,
            "steps": steps,
            "bank_var": comp.bank_var,
            "power_factor_after": comp.power_factor_after,
            "ratio_pct": comp.ratio_after_pct,
        }
        notes = [
            TextContent(key="table.note.draft"),
            TextContent(key="table.note.comp_formula", args={"source": comp.formula_source}),
        ]
        tables.append(TableData(name="compensation", definition=cfg.tables["compensation"], rows=[row], notes=notes))
    er = calc.earthing
    if er is not None:
        by_id = {e.id: e for e in spec.earthing.electrodes}
        erows: list[dict[str, Cell]] = []
        for res in er.electrodes.values():
            e = by_id[res.id]
            d: Cell = None
            if res.d_m is not None:
                d = TextContent(key="table.d_assumed" if res.d_assumed else "table.d_given", args={"d": f"{res.d_m:g}"})
            erows.append(
                {
                    "id": res.id,
                    "type": TextContent(key=f"earth.type.{res.type}"),
                    "length_m": e.length_m,
                    "area_m2": e.area_m2,
                    "d_m": d,
                    "rho": er.soil_resistivity_ohm_m,
                    "formula": None if res.formula is None else TextContent(key=f"earth.formula.{res.formula}"),
                    "resistance_ohm": res.resistance_ohm,
                }
            )
        enotes = [
            TextContent(key="table.note.draft"),
            TextContent(key="table.note.earth_formula", args={"source": er.formula_source}),
        ]
        if er.soil_source is not None:
            flag = "verified" if er.soil_verified else "unverified"
            enotes.append(TextContent(key=f"table.note.soil_{flag}", args={"source": er.soil_source}))
        if er.lower_bound_ohm is not None and er.best_single_ohm is not None:
            enotes.append(
                TextContent(
                    key="earth.bounds",
                    args={"low": f"{er.lower_bound_ohm:.2f}", "high": f"{er.best_single_ohm:.2f}"},
                )
            )
        lim = spec.limits.earth_resistance_ohm
        if lim is not None:
            enotes.append(
                TextContent(key="table.note.earth_limit", args={"value": f"{lim.value:g}", "source": lim.source})
            )
        tables.append(TableData(name="earthing", definition=cfg.tables["earthing"], rows=erows, notes=enotes))
    lr = calc.lighting
    if lr is not None:
        rooms = {r.id: r for r in spec.rooms}
        lrows: list[dict[str, Cell]] = []
        for res in lr.rooms.values():
            room = rooms[res.id]
            lrows.append(
                {
                    "id": res.id,
                    "name": room.name,
                    "area_m2": res.area_m2,
                    "room_index": res.room_index,
                    "utilisation": res.utilisation,
                    "maintenance_factor": res.maintenance_factor,
                    "luminaire": room.luminaire,
                    "count": res.count,
                    "required_lux": res.required_lux,
                    "achieved_lux": res.achieved_lux,
                    "power_w": res.power_w,
                    "power_density_w_m2": res.power_density_w_m2,
                }
            )
        lnotes = [
            TextContent(key="table.note.draft"),
            TextContent(key="table.note.lumen_formula", args={"source": lr.formula_source}),
        ]
        sources = sorted(
            {r.required_lux.source for r in spec.rooms} | {r.maintenance_factor.source for r in spec.rooms}
        )
        lnotes += [TextContent(key="table.note.lux_source", args={"source": src}) for src in sources]
        tables.append(TableData(name="lighting", definition=cfg.tables["lighting"], rows=lrows, notes=lnotes))
    ltr, lp = calc.lightning, spec.lightning
    if ltr is not None and lp is not None:
        quantities: list[tuple[str, float | int | str, str | None, str | None]] = [
            ("protection_level", ltr.protection_level, None, None),
            ("dimensions", f"{lp.length_m:g} x {lp.width_m:g} x {lp.height_m:g}", "m", None),
            ("perimeter", ltr.perimeter_m, "m", None),
            ("max_down_spacing", lp.max_down_spacing_m.value, "m", lp.max_down_spacing_m.source),
            ("min_down", lp.min_down_conductors.value, None, lp.min_down_conductors.source),
            ("required_down", ltr.required_down, None, None),
            ("designed_down", ltr.designed_down, None, None),
            ("mean_spacing", round(ltr.mean_spacing_m, 2), "m", None),
            ("max_mesh", lp.max_mesh_m.value, "m", lp.max_mesh_m.source),
            ("mesh", ltr.mesh_m, "m", None),
            ("roof_lines", f"{ltr.lines_along_length} + {ltr.lines_along_width}", None, None),
            ("roof_conductor", ltr.roof_conductor_m, "m", None),
            ("down_conductor", ltr.down_conductor_m, "m", None),
            ("electrodes", ", ".join(lp.electrodes) or "-", None, None),
        ]
        qrows: list[dict[str, Cell]] = [
            {
                "item": TextContent(key=f"lps.item.{key}"),
                "value": value if isinstance(value, str) else f"{value:g}",
                "unit": unit,
                "source": src,
            }
            for key, value, unit, src in quantities
        ]
        qnotes = [TextContent(key="table.note.draft"), TextContent(key="table.note.lps_method")]
        tables.append(TableData(name="lightning", definition=cfg.tables["lightning"], rows=qrows, notes=qnotes))
    mr = calc.modules
    if mr is not None:
        mrows: list[dict[str, Cell]] = []
        for pm in mr.panels.values():
            breakers = [d for d in pm.devices if d.kind == "breaker"]
            mrows.append(
                {
                    "panel": pm.id,
                    "breakers_1p": sum(1 for d in breakers if d.poles == 1),
                    "breakers_3p": sum(1 for d in breakers if d.poles == 3),
                    "meters": sum(1 for d in pm.devices if d.kind == "meter"),
                    "modules": pm.modules,
                    "spare_pct": pm.spare_pct,
                    "spare_modules": pm.spare_modules,
                    "total_modules": pm.total_modules,
                    "enclosure": pm.enclosure,
                    "capacity": pm.capacity,
                }
            )
        mnotes = [TextContent(key="table.note.draft"), TextContent(key="table.note.modules", args={"pack": mr.pack})]
        lim = spec.limits.panel_spare_pct
        if lim is not None:
            sargs: dict[str, str | int] = {"value": f"{lim.value:g}", "source": lim.source}
            mnotes.append(TextContent(key="table.note.spare_limit", args=sargs))
        else:
            mnotes.append(TextContent(key="table.note.spare_none"))
        tables.append(TableData(name="panel_modules", definition=cfg.tables["panel_modules"], rows=mrows, notes=mnotes))
    md = calc.main_devices
    if md is not None:
        drows: list[dict[str, Cell]] = []
        for dev in md.devices:
            size = None if dev.width_mm is None else f"{dev.width_mm:g} x {dev.height_mm:g} x {dev.depth_mm:g}"
            loss = dev.loss_w
            drows.append(
                {
                    "id": dev.element_id,
                    "role": TextContent(key=f"main.role.{dev.role}"),
                    "required_a": dev.required_a,
                    "poles": dev.poles,
                    "device": dev.device,
                    "rated_a": dev.rated_a,
                    "size": size,
                    "loss_w": loss,
                }
            )
        if md.busbar is not None or md.busbar_largest_a is not None:
            drows.append(
                {
                    "id": md.panel,
                    "role": TextContent(key="main.role.busbar"),
                    "required_a": md.devices[0].load_a if md.devices else None,
                    "poles": None,
                    "device": md.busbar,
                    "rated_a": md.busbar_rated_a,
                    "size": None if md.busbar_mm2 is None else f"{md.busbar_mm2:g} mm2",
                    "loss_w": None,
                }
            )
        limit = "-" if md.max_dissipation_w is None else f"{md.max_dissipation_w:g} W"
        largs: dict[str, str | int] = {
            "loss": f"{md.loss_w:.1f}",
            "enclosure": md.enclosure or "-",
            "limit": limit,
            "source": md.loss_source,
        }
        dnotes = [
            TextContent(key="table.note.draft"),
            TextContent(key="table.note.main_devices", args={"pack": md.pack}),
            TextContent(key="table.note.main_loss", args=largs),
        ]
        tables.append(TableData(name="main_devices", definition=cfg.tables["main_devices"], rows=drows, notes=dnotes))
    sc = calc.short_circuit
    if sc is not None:
        srows: list[dict[str, Cell]] = [
            {
                "id": pt.id,
                "location": pt.location,
                "z_mohm": pt.z_ohm * 1000,
                "ik3max_ka": pt.ik3max_ka,
                "device": pt.device,
                "breaking_ka": pt.breaking_ka,
                "ik1min_a": pt.ik1min_a,
                "instant_trip_a": pt.instant_trip_a,
            }
            for pt in sc.points
        ]
        imp = sc.impedances
        snotes = [
            TextContent(key="table.note.draft"),
            TextContent(
                key="table.note.short_circuit",
                args={
                    "c": f"{imp.c_max:g}",
                    "kind": imp.source_kind,
                    "supply": imp.source_text,
                    "source": imp.method_source,
                },
            ),
        ]
        snotes.append(TextContent(key="table.note.short_circuit_min", args={"source": MIN_SOURCE}))
        tables.append(TableData(name="short_circuit", definition=cfg.tables["short_circuit"], rows=srows, notes=snotes))
    if sc is not None and sc.pairs:
        result = {True: "sel.result.current", False: "sel.result.table", None: "sel.result.unknown"}
        prows: list[dict[str, Cell]] = [
            {
                "upstream": p.upstream,
                "downstream": p.downstream,
                "ratio": p.ratio,
                "ik3max_ka": p.ik3max_ka,
                "instant_trip_a": p.upstream_instant_a,
                "result": TextContent(key=result[p.current_selective]),
            }
            for p in sc.pairs
        ]
        rlim = spec.limits.selectivity_ratio
        rargs: dict[str, str | int] = {"value": "-" if rlim is None else f"{rlim.value:g}", "source": "-"}
        if rlim is not None:
            rargs["source"] = rlim.source
        pnotes = [
            TextContent(key="table.note.draft"),
            TextContent(key="table.note.selectivity_ratio", args=rargs),
            TextContent(key="table.note.selectivity", args={"source": SEL_SOURCE}),
        ]
        tables.append(TableData(name="selectivity", definition=cfg.tables["selectivity"], rows=prows, notes=pnotes))
    gr = calc.generator
    if gr is not None:
        grows: list[dict[str, Cell]] = [
            {
                "id": x.id,
                "role": TextContent(key=f"gen.role.{x.kind}"),
                "power_kw": x.power_w / 1000,
                "power_factor": x.power_factor,
                "kva": x.apparent_va / 1000,
                "device": None,
            }
            for x in gr.loads
        ]
        grows.append(
            {
                "id": gr.id,
                "role": TextContent(key="gen.role.required"),
                "power_kw": gr.required_kw,
                "power_factor": None,
                "kva": gr.required_kva,
                "device": gr.chosen,
            }
        )
        if gr.motor is not None and gr.start_load_kva is not None:
            grows.append(
                {
                    "id": gr.motor,
                    "role": TextContent(key="gen.role.motor_start"),
                    "power_kw": None,
                    "power_factor": None,
                    "kva": gr.start_load_kva,
                    "device": None if gr.set_motor_start_kva is None else f"{gr.set_motor_start_kva:g} kVA",
                }
            )
        dsrc = gr.derating_source or "-"
        gnotes = [
            TextContent(key="table.note.draft"),
            TextContent(key="table.note.generator", args={"d": f"{gr.derating:g}", "source": dsrc, "pack": gr.pack}),
        ]
        tables.append(TableData(name="generator", definition=cfg.tables["generator"], rows=grows, notes=gnotes))
    tr = calc.transformer
    if tr is not None:
        trows: list[dict[str, Cell]] = [
            {"item": TextContent(key=f"tr.item.{k}"), "value": v, "unit": u}
            for k, v, u in (
                ("sn", tr.sn_kva, "kVA"),
                ("uk", tr.uk_pct, "%"),
                ("primary", tr.primary_kv, "kV"),
                ("demand", tr.demand_kva, "kVA"),
                ("loading", tr.loading_pct, "%"),
                ("in_lv", tr.in_lv_a, "A"),
                ("incoming", tr.incoming_rated_a, "A"),
            )
        ]
        tlim = spec.limits.transformer_loading_pct
        targs: dict[str, str | int] = {
            "id": tr.id,
            "group": tr.vector_group or "-",
            "device": tr.incoming_device or "-",
            "limit": "-" if tlim is None else f"{tlim.value:g} % ({tlim.source})",
        }
        tnotes = [TextContent(key="table.note.draft"), TextContent(key="table.note.transformer", args=targs)]
        tables.append(TableData(name="transformer", definition=cfg.tables["transformer"], rows=trows, notes=tnotes))
    if calc.weak_current:
        wrows: list[dict[str, Cell]] = []
        for ws in calc.weak_current:
            wrows += [
                {
                    "system": ws.id,
                    "id": b.panel,
                    "outlets": b.outlets,
                    "riser_m": b.riser_m,
                    "outlet_cable_m": b.outlet_cable_m,
                    "cable": ws.cable,
                }
                for b in ws.boxes
            ]
            wrows.append(
                {
                    "system": ws.id,
                    "id": TextContent(key="wc.total"),
                    "outlets": ws.total_outlets,
                    "riser_m": ws.riser_total_m,
                    "outlet_cable_m": ws.outlet_cable_total_m,
                    "cable": ws.cable,
                }
            )
        wnotes = [TextContent(key="table.note.draft"), TextContent(key="table.note.weak_current")]
        wnotes += [
            TextContent(key="table.note.wc_allowance", args={"system": ws.id, "source": ws.allowance_source})
            for ws in calc.weak_current
            if ws.allowance_source is not None
        ]
        tables.append(TableData(name="weak_current", definition=cfg.tables["weak_current"], rows=wrows, notes=wnotes))
    if calc.plumbing:
        prows: list[dict[str, Cell]] = [
            {
                "riser": r.id,
                "id": seg.panel,
                "fixtures": sum(seg.fixtures.values()),
                "own_units": seg.own_units,
                "units": seg.units,
                "dn": seg.dn,
            }
            for r in calc.plumbing
            for seg in r.segments
        ]
        pnotes = [TextContent(key="table.note.draft"), TextContent(key="table.note.plumbing")]
        pnotes += [
            TextContent(
                key="table.note.plumbing_pack." + ("verified" if r.pack_verified else "unverified"),
                args={"riser": r.id, "pack": r.pack, "service": r.service, "source": r.step_source or "-"},
            )
            for r in calc.plumbing
        ]
        tables.append(TableData(name="plumbing", definition=cfg.tables["plumbing"], rows=prows, notes=pnotes))
    if spec.project.data_pack is not None:
        from ampergate.layout.bom import build_bom

        tables += build_bom(spec, calc, load_pack(spec.project.data_pack))
    return tables


def format_cell(value: Cell, fmt: Format) -> TextContent:
    """Cell content for drawings: numbers formatted by the column format."""
    if value is None:
        return TextContent(literal="-")
    if isinstance(value, TextContent):
        return value
    if isinstance(value, str):
        return TextContent(literal=value)
    if fmt == "int":
        return TextContent(literal=f"{value:.0f}")
    if fmt == "1f":
        return TextContent(literal=f"{value:.1f}")
    if fmt == "2f":
        return TextContent(literal=f"{value:.2f}")
    return TextContent(literal=f"{value:g}")


@dataclass(frozen=True)
class _Slot:
    """A column of the sheet that takes table rows."""

    x: float
    bottom: float


Size = tuple[float, float]


def _sizes(tpl: Template) -> list[Size]:
    """Sheets for tables, smallest first: the template's own up to `max_sheet_w`."""
    fitting = [(s.width, s.height) for s in tpl.sheets if s.width <= config().page.max_sheet_w]
    return sorted(fitting, key=lambda s: (s[0] * s[1], s))


def _bottom(spec: Spec, tpl: Template, size: Size, x: float, w: float) -> float:
    """Lowest y a column at `x` may reach: above the title block when it stands over it."""
    pg = config().page
    over = x + w > size[0] - pg.frame_inset - tpl.title_block.width - pg.block_gap
    return pg.frame_inset + pg.block_gap + (block_height(spec, tpl) if over else 0.0)


def _slots(spec: Spec, tpl: Template, size: Size, w: float) -> list[_Slot]:
    """Columns of width `w` side by side."""
    pg = config().page
    out: list[_Slot] = []
    x = pg.margin
    while x + w <= size[0] - pg.margin + 1e-9:
        out.append(_Slot(x, _bottom(spec, tpl, size, x, w)))
        x += w + pg.column_gap
    return out


def _heading_h() -> float:
    return 2 * config().page.title_height


def _notes(table: TableData, width: float) -> list[Label]:
    pg = config().page
    return [
        wrapped(key_label(n.key, pg.note_height, "note", **_args(n)), width) for n in table.notes if n.key is not None
    ]


def _notes_h(table: TableData, width: float) -> float:
    gap = config().page.note_line - config().page.note_height
    return sum(lb.block + gap for lb in _notes(table, width))


def _height(table: TableData) -> float:
    """Title, rows and notes of a table that shares its sheet."""
    rows = (len(table.rows) + 1) * config().page.row_height
    return _heading_h() + rows + _notes_h(table, _width(table))


def _table_w(table: TableData) -> float:
    return sum(c.width for c in table.definition.columns)


def _width(table: TableData) -> float:
    """Room the table needs with its title; notes are broken to it."""
    return max(_table_w(table), _title(table, 99, 99).width, config().page.min_note_w)


def _args(content: TextContent) -> dict[str, str]:
    return {k: str(v) for k, v in content.args.items()}


def _title(table: TableData, page: int, pages: int) -> Label:
    pg = config().page
    return key_label(table.definition.title, pg.title_height, "heading", page=str(page), pages=str(pages))


def _fill(table: TableData, first: int, slots: list[_Slot], size: Size) -> list[range]:
    """Rows from `first` on, one range per column; a strong row is not left last in a column."""
    pg = config().page
    top = size[1] - pg.margin - _heading_h() - _notes_h(table, size[0] - 2 * pg.margin)
    out: list[range] = []
    for slot in slots:
        room = top - slot.bottom
        end = min(first + max(int((room + 1e-6) // pg.row_height) - 1, 0), len(table.rows))
        while first < end < len(table.rows) and end - 1 in table.strong:
            end -= 1
        out.append(range(first, end))
        first = end
        if first == len(table.rows):
            break
    return [r for r in out if len(r)]


def _paginate(spec: Spec, tpl: Template, table: TableData, size: Size, w: float) -> list[list[range]] | None:
    """Row ranges per page and column on sheets of one size; None when no row fits."""
    slots = _slots(spec, tpl, size, w)
    pages: list[list[range]] = []
    first = 0
    while first < len(table.rows):
        page = _fill(table, first, slots, size)
        if not page:
            return None
        pages.append(page)
        first = page[-1].stop
    return pages


def _grid(table: TableData, rows: range, x: float, y: float) -> Table:
    pg = config().page
    columns = [
        Column(width=c.width, header=TextContent(key=c.header), align="l" if c.format == "text" else "r")
        for c in table.definition.columns
    ]
    return Table(
        ref="sheet",
        role="table",
        x=x,
        y=y,
        row_height=pg.row_height,
        text_height=pg.text_height,
        columns=columns,
        rows=[[format_cell(table.rows[i].get(c.field), c.format) for c in table.definition.columns] for i in rows],
        strong=[n for n, i in enumerate(rows) if i in table.strong],
    )


def _put_notes(canvas: Canvas, table: TableData, x: float, y: float, width: float) -> None:
    """The notes with their top at y."""
    gap = config().page.note_line - config().page.note_height
    for lb in _notes(table, width):
        canvas.text("sheet", x, y, lb, "tl")
        y -= lb.block + gap


def layout_tables(spec: Spec, table: TableData) -> list[Drawing]:
    """The table on as few sheets as possible: rows flow in columns side by side, the header is
    repeated, notes stand below the title of every sheet, free to run over the columns (D-105)."""
    pg = config().page
    tpl = load_template(spec.project.template)
    w = _table_w(table)
    best: tuple[int, float] | None = None
    size: Size = (0.0, 0.0)
    pages: list[list[range]] = []
    sizes = _sizes(tpl)
    for s in sizes if table.rows else []:
        found = _paginate(spec, tpl, table, s, w)
        if found is not None and (best is None or (len(found), s[0] * s[1]) < best):
            best, size, pages = (len(found), s[0] * s[1]), s, found
    if best is None:  # an empty table, or one wider than every sheet
        need = _height(table) + pg.margin + pg.frame_inset + pg.block_gap + block_height(spec, tpl)
        size = fit_sheet(tpl, max(_width(table), tpl.title_block.width) + 2 * pg.margin, need)
        pages = [[range(len(table.rows))]]
    out: list[Drawing] = []
    for n, page in enumerate(pages, start=1):
        here = size
        if n == len(pages) > 1:  # the rest may need a smaller sheet only
            for s in sizes:
                rest = _fill(table, page[0].start, _slots(spec, tpl, s, w), s)
                if rest and rest[-1].stop == len(table.rows):
                    here, page = s, rest
                    break
        canvas = Canvas()
        top = here[1] - pg.margin
        title = _title(table, n, len(pages))
        canvas.text("sheet", pg.margin, top, title, "tl")
        note_w = here[0] - 2 * pg.margin
        _put_notes(canvas, table, pg.margin, top - pg.title_height - 2, note_w)
        for i, rows in enumerate(page):
            x = pg.margin + i * (w + pg.column_gap)
            canvas.items.append(_grid(table, rows, x, top - _heading_h() - _notes_h(table, note_w)))
        out.append(finish(spec, canvas, here, title.content, pg.frame_inset, [], page=(n, len(pages))))
    return out


def _stack(
    spec: Spec, tpl: Template, tables: list[TableData], size: Size
) -> list[tuple[TableData, float, float]] | None:
    """Whole tables below each other in columns, the widest first so that
    columns waste little: (table, x, top); None when they do not fit."""
    pg = config().page
    out: list[tuple[TableData, float, float]] = []
    top = size[1] - pg.margin
    x, y, w = pg.margin, top, 0.0
    for tb in sorted(tables, key=_width, reverse=True):
        h = _height(tb)
        w = w or _width(tb)
        bottom = _bottom(spec, tpl, size, x, w)
        if y - h < bottom and y < top:
            x, y, w = x + w + pg.column_gap, top, _width(tb)
            bottom = _bottom(spec, tpl, size, x, w)
        if y - h < bottom or x + w > size[0] - pg.margin + 1e-9:
            return None
        out.append((tb, x, y))
        y -= h + pg.block_gap
    return out


def layout_results(spec: Spec, tables: list[TableData]) -> tuple[list[Drawing], list[TableData]]:
    """Small tables sharing sheets, and the tables that need their own."""
    pg = config().page
    tpl = load_template(spec.project.template)

    def place(group: list[TableData]) -> tuple[Size, list[tuple[TableData, float, float]]] | None:
        for size in _sizes(tpl):
            placed = _stack(spec, tpl, group, size)
            if placed is not None:
                return size, placed
        return None

    groups: list[list[TableData]] = []
    own: list[TableData] = []
    for tb in tables:
        if len(tb.rows) > pg.small_rows or place([tb]) is None:
            own.append(tb)
        elif groups and place([*groups[-1], tb]) is not None:
            groups[-1].append(tb)
        else:
            groups.append([tb])
    out: list[Drawing] = []
    for n, group in enumerate(groups, start=1):
        found = place(group)
        assert found is not None
        size, placed = found
        canvas = Canvas()
        for tb, x, y in placed:
            canvas.text("sheet", x, y, _title(tb, 1, 1), "tl")
            canvas.items.append(_grid(tb, range(len(tb.rows)), x, y - _heading_h()))
            below = y - _heading_h() - (len(tb.rows) + 1) * pg.row_height
            _put_notes(canvas, tb, x, below - pg.note_line + pg.note_height, _width(tb))
        name = TextContent(key="drawing.title.results", args={"page": str(n), "pages": str(len(groups))})
        out.append(finish(spec, canvas, size, name, pg.frame_inset, []))
    return out, own
