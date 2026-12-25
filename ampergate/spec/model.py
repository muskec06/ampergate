# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Spec model: the input file (`SpecFile`) and the expanded, concrete spec (`Spec`).

Units: power W, voltage V, length m.
"""

from __future__ import annotations

import re
from itertools import pairwise
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ampergate.i18n.errors import fail

ID_PATTERN = r"^[a-z0-9][a-z0-9-]*$"
ID_RE = re.compile(ID_PATTERN)

ElementId = Annotated[str, Field(pattern=ID_PATTERN, max_length=64)]
PositiveFloat = Annotated[float, Field(gt=0)]
PowerFactor = Annotated[float, Field(gt=0, le=1)]


class _Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


Language = Literal["en", "tr"]
SystemType = Literal["TN-C", "TN-S", "TN-C-S", "TT", "IT"]
MeterKind = Literal["none", "single-phase", "three-phase"]
CircuitKind = Literal["lighting", "socket", "fixed-load", "motor", "spare"]
Phase = Literal["L1", "L2", "L3", "L123"]


class SelectionDefaults(_Strict):
    """Data pack keys used when a feeder or circuit does not give its own cable or breaker."""

    cable_type_1ph: ElementId
    cable_type_3ph: ElementId
    breaker_series: Annotated[list[ElementId], Field(min_length=1)]
    installation: ElementId


class Project(_Strict):
    name: Annotated[str, Field(min_length=1)]
    language: Language = "en"
    profile: Annotated[str, Field(min_length=1)]
    power_factor: PowerFactor
    data_pack: ElementId | None = None
    defaults: SelectionDefaults | None = None
    template: ElementId = "generic"
    import_status: Literal["draft", "confirmed"] | None = None
    """Set by `draft-spec` (phase 7, D-063): `check` refuses a draft until the engineer sets confirmed."""


class CableSpec(_Strict):
    """A given cable: data pack cable type and cross-section."""

    type: ElementId
    mm2: PositiveFloat


class BreakerSpec(_Strict):
    """A given breaker: data pack series and rated current."""

    series: ElementId
    rated_a: PositiveFloat


class SupplySource(_Strict):
    """What feeds the building, for short-circuit calculation (phase 9, D-070).

    network: three-phase short-circuit current at the supply point, as stated by the distribution
    company; transformer: an own MV/LV transformer by rated power, short-circuit voltage and
    optionally load losses. The source names the document the values come from.
    """

    kind: Literal["network", "transformer"]
    ik_ka: PositiveFloat | None = None
    sn_kva: PositiveFloat | None = None
    uk_pct: Annotated[float, Field(gt=0, lt=100)] | None = None
    pk_w: PositiveFloat | None = None
    source: Annotated[str, Field(min_length=1)]
    verified: bool = False

    @model_validator(mode="after")
    def _fields(self) -> Self:
        if self.kind == "network" and (self.ik_ka is None or self.sn_kva or self.uk_pct or self.pk_w):
            raise fail("spec_source_network")
        if self.kind == "transformer" and (self.sn_kva is None or self.uk_pct is None or self.ik_ka):
            raise fail("spec_source_transformer")
        return self


class Supply(_Strict):
    voltage_v: PositiveFloat
    phases: Literal[1, 3]
    system: SystemType
    source: SupplySource | None = None


class Meter(_Strict):
    kind: MeterKind
    id: ElementId | None = None


class Feeder(_Strict):
    length_m: PositiveFloat
    phases: Literal[1, 3] | None = None
    cable: CableSpec | None = None
    breaker: BreakerSpec | None = None
    meter: Meter | None = None
    installation: str | None = None


class DemandFactor(_Strict):
    """A demand (diversity) factor applied to a panel's installed power; always cites its source."""

    value: Annotated[float, Field(gt=0, le=1)]
    source: Annotated[str, Field(min_length=1)]
    verified: bool = False


class PowerBand(_Strict):
    """Factor for the part of installed power up to `up_to_w` (above the previous band); None = the rest."""

    up_to_w: Annotated[float, Field(gt=0)] | None
    factor: Annotated[float, Field(gt=0, le=1)]


class CountBand(_Strict):
    """Factor when the number of counted panels is in [from_count, to_count] (None = no upper end)."""

    from_count: Annotated[int, Field(ge=1)]
    to_count: Annotated[int, Field(ge=1)] | None
    factor: Annotated[float, Field(gt=0, le=1)]


class DemandMethod(_Strict):
    """A demand rule from a rule profile (docs/rules.md), selected by a panel's `demand_method`.

    - bands: demand = sum over power bands of factor x the installed power in that band, then at
      least `min_demand_w`.
    - by-count: n = number of panels below this one whose demand_method is `counts`; demand =
      factor(n) x installed power of those panels + demand of the other children + own loads.
      Without a band for n the counted panels add their own demand (note `demand-no-band`).
    """

    id: Annotated[str, Field(min_length=1)]
    method: ElementId
    kind: Literal["bands", "by-count"]
    bands: list[PowerBand] = []
    min_demand_w: Annotated[float, Field(ge=0)] | None = None
    counts: ElementId | None = None
    count_bands: list[CountBand] = []
    source: Annotated[str, Field(min_length=1)]
    verified: bool = False
    note: str | None = None

    @model_validator(mode="after")
    def _shape(self) -> Self:
        if self.kind == "bands":
            if not self.bands or self.counts is not None or self.count_bands:
                raise fail("demand_bands_shape")
            tops = [b.up_to_w for b in self.bands]
            if tops[-1] is not None or None in tops[:-1] or tops[:-1] != sorted(set(tops[:-1])):  # type: ignore[type-var]
                raise fail("demand_bands_order")
        elif self.counts is None or not self.count_bands or self.bands or self.min_demand_w is not None:
            raise fail("demand_count_shape")
        return self


class Limit(_Strict):
    """A limit given in the spec for a check; always cites its source."""

    value: float
    source: Annotated[str, Field(min_length=1)]
    verified: bool = False


class VdLimit(Limit):
    """Voltage-drop limit in percent of the phase voltage; `scope` says which drop it bounds:
    the element's own segment, or the cumulative drop from the root panel to the element's end."""

    scope: Literal["segment", "cumulative"]


class RuleRef(_Strict):
    """A rule without a numeric limit (e.g. a selection inequality): its source and verified flag."""

    source: Annotated[str, Field(min_length=1)]
    verified: bool = False


class ReactiveLimit(Limit):
    """Most inductive reactive power, % of active power, for installations whose apparent power
    is at least `min_va` (VA); the band with the largest `min_va` not above the power applies."""

    min_va: Annotated[float, Field(ge=0)]


class Limits(_Strict):
    """Limits for the built-in checks; a check without its limit is reported as not checked."""

    phase_imbalance_pct: Limit | None = None
    cable_breaker_coordination: RuleRef | None = None
    min_cross_section_mm2: dict[Literal["feeder", "lighting", "socket", "fixed-load", "motor"], Limit] = {}
    voltage_drop_pct: dict[Literal["feeder", "lighting", "socket", "fixed-load", "motor", "final"], VdLimit] = {}
    reactive_ratio_pct: list[ReactiveLimit] = []
    earth_resistance_ohm: Limit | None = None
    panel_spare_pct: Limit | None = None
    selectivity_ratio: Limit | None = None
    transformer_loading_pct: Limit | None = None


class CircuitEntry(_Strict):
    """A circuit as written in the file; `id` is local to its panel or template."""

    id: ElementId
    kind: CircuitKind
    power_w: Annotated[float, Field(ge=0)] | None = None
    count: Annotated[int, Field(ge=1)] | None = None
    unit_power_w: Annotated[float, Field(ge=0)] | None = None
    phase: Phase | None = None
    length_m: PositiveFloat | None = None
    power_factor: PowerFactor | None = None
    installation: str | None = None
    cable: CableSpec | None = None
    breaker: BreakerSpec | None = None

    @model_validator(mode="after")
    def _power(self) -> Self:
        has_power = self.power_w is not None
        has_count = self.count is not None or self.unit_power_w is not None
        if has_power and has_count:
            raise fail("spec_power_both")
        if has_count and (self.count is None or self.unit_power_w is None):
            raise fail("spec_count_unit")
        if not has_power and not has_count and self.kind != "spare":
            raise fail("spec_power_required")
        return self


def _check_load(declared: float | None, circuits: list[CircuitEntry]) -> None:
    if declared is not None and circuits:
        raise fail("spec_load_both")


def _check_demand(factor: DemandFactor | None, method: str | None) -> None:
    if factor is not None and method is not None:
        raise fail("spec_demand_both")


class PanelTemplate(_Strict):
    name: Annotated[str, Field(min_length=1)]
    feeder: Feeder | None = None
    demand_factor: DemandFactor | None = None
    demand_method: ElementId | None = None
    declared_power_w: Annotated[float, Field(ge=0)] | None = None
    enclosure: ElementId | None = None
    circuits: list[CircuitEntry] = []

    @model_validator(mode="after")
    def _load(self) -> Self:
        _check_load(self.declared_power_w, self.circuits)
        _check_demand(self.demand_factor, self.demand_method)
        return self


class PanelEntry(_Strict):
    """A panel as written in the file: concrete, or a group of template instances."""

    id: ElementId
    name: Annotated[str, Field(min_length=1)] | None = None
    parent: ElementId | None = None
    level: ElementId | None = None
    feeder: Feeder | None = None
    demand_factor: DemandFactor | None = None
    demand_method: ElementId | None = None
    declared_power_w: Annotated[float, Field(ge=0)] | None = None
    enclosure: ElementId | None = None
    circuits: list[CircuitEntry] = []
    template: ElementId | None = None
    count: Annotated[int, Field(ge=1, le=999)] | None = None
    ids: list[ElementId] | None = None

    @model_validator(mode="after")
    def _shape(self) -> Self:
        _check_demand(self.demand_factor, self.demand_method)
        if self.template is None:
            if self.count is not None or self.ids is not None:
                raise fail("spec_count_needs_template")
            if self.name is None:
                raise fail("spec_name_required")
            _check_load(self.declared_power_w, self.circuits)
            return self
        if self.declared_power_w is not None or self.circuits:
            raise fail("spec_instance_load")
        if (self.count is None) == (self.ids is None):
            raise fail("spec_instance_count")
        if self.ids is not None and len(self.ids) == 0:
            raise fail("spec_ids_empty")
        return self


Text = Annotated[str, Field(min_length=1)]


class Engineer(_Strict):
    name: Text | None = None
    title: Text | None = None
    chamber_no: Text | None = None
    diploma_no: Text | None = None


class Revision(_Strict):
    """One line of the revision table, oldest first in the list."""

    rev: Annotated[str, Field(pattern=r"^[A-Za-z0-9]{1,4}$")]  # not "no": YAML reads that as false
    date: Text
    text: Text
    by: Text | None = None


class Document(_Strict):
    """Title block data (antet): who the project is for, where, by whom. All optional; a drawing
    template marks the fields it requires."""

    owner: Text | None = None
    address: Text | None = None
    province: Text | None = None
    district: Text | None = None
    block: Text | None = None
    parcel: Text | None = None
    map_sheet: Text | None = None
    stage: Text | None = None
    date: Text | None = None
    revision: Text | None = None
    revisions: list[Revision] = []
    drawing_prefix: Annotated[str, Field(pattern=r"^[A-Z0-9]{1,6}$")] | None = None
    designer: Engineer = Engineer()
    drawn_by: Text | None = None
    checked_by: Text | None = None

    @model_validator(mode="after")
    def _revisions(self) -> Self:
        numbers = [r.rev for r in self.revisions]
        if len(set(numbers)) != len(numbers):
            raise fail("spec_revision_duplicate")
        if self.revisions and self.revision is not None and self.revision != numbers[-1]:
            raise fail("spec_revision_mismatch", last=numbers[-1])
        return self

    def current_revision(self) -> str | None:
        return self.revisions[-1].rev if self.revisions else self.revision


class Level(_Strict):
    """A storey; `elevation_m` is the finished floor level relative to the entrance (phase 15, D-098)."""

    id: ElementId
    name: Text
    elevation_m: float | None = None


class Building(_Strict):
    """Storeys from the lowest to the highest; panels name theirs with `level`."""

    levels: Annotated[list[Level], Field(min_length=1)]

    @model_validator(mode="after")
    def _levels(self) -> Self:
        ids = [x.id for x in self.levels]
        if len(set(ids)) != len(ids):
            raise fail("spec_level_duplicate")
        heights = [x.elevation_m for x in self.levels if x.elevation_m is not None]
        if any(b <= a for a, b in pairwise(heights)):
            raise fail("spec_level_order")
        return self


class SoilResistivity(_Strict):
    """Soil resistivity in ohm m; the source names a measurement report or says it is assumed."""

    value: PositiveFloat
    source: Text
    measured: bool = False
    verified: bool = False


class Site(_Strict):
    """Physical site data for earthing (D-046)."""

    soil_resistivity: SoilResistivity | None = None


ElectrodeType = Literal["rod", "strip", "plate", "ring", "foundation"]


class Electrode(_Strict):
    """One earth electrode. Lengths m, diameter/width/thickness mm; `length_m` is the rod length,
    strip/ring/foundation conductor length, or plate height."""

    id: ElementId
    type: ElectrodeType
    length_m: PositiveFloat
    width_m: PositiveFloat | None = None
    diameter_mm: PositiveFloat | None = None
    thickness_mm: PositiveFloat | None = None
    depth_m: Annotated[float, Field(ge=0)] | None = None
    area_m2: PositiveFloat | None = None

    @model_validator(mode="after")
    def _dims(self) -> Self:
        if self.type == "foundation" and self.area_m2 is None:
            raise fail("electrode_foundation_area")
        if self.type == "plate" and self.width_m is None:
            raise fail("electrode_plate_width")
        if self.type != "plate" and self.width_m is not None:
            raise fail("electrode_width_only_plate")
        return self


class Earthing(_Strict):
    electrodes: list[Electrode] = []


class Compensation(_Strict):
    """Reactive power compensation: bank in panel `panel`, target power factor with its source."""

    panel: ElementId
    target_power_factor: PowerFactor
    source: Text
    verified: bool = False
    step_series: ElementId | None = None
    existing_kvar: Annotated[float, Field(ge=0)] = 0.0


Fraction = Annotated[float, Field(ge=0, le=1)]


class CitedValue(_Strict):
    """A design input value with its source (e.g. required illuminance, maintenance factor)."""

    value: PositiveFloat
    source: Text
    verified: bool = False


class MvCell(_Strict):
    """An MV cell as given by the designer (phase 12, D-084); label and rating are not checked."""

    id: ElementId
    kind: Literal["incoming", "metering", "protection", "coupling", "transformer"]
    label: Text
    rated_a: PositiveFloat | None = None


class SubTransformer(_Strict):
    id: ElementId
    vector_group: Text | None = None


class Substation(_Strict):
    """Own MV/LV substation; transformer ratings come from supply.source (kind transformer)."""

    id: ElementId
    name: Text
    primary_kv: PositiveFloat
    transformer: SubTransformer
    mv_cells: list[MvCell] = []

    @model_validator(mode="after")
    def _one_transformer_cell(self) -> Self:
        if [c.kind for c in self.mv_cells].count("transformer") != 1:
            raise fail("spec_substation_cells")
        return self


class Generator(_Strict):
    """Standby generator (phase 10, D-075): the panels (with their subtree, through the panel demand)
    and extra circuits it backs; site derating and motor-start multiple as cited values."""

    id: ElementId
    panels: list[ElementId] = []
    circuits: list[str] = []
    derating: CitedValue | None = None
    motor_start_multiple: CitedValue | None = None

    @model_validator(mode="after")
    def _loads(self) -> Self:
        if not self.panels and not self.circuits:
            raise fail("spec_generator_empty")
        return self


WeakKind = Literal["data", "phone", "tv", "intercom", "fire-alarm", "cctv"]


class WeakSystem(_Strict):
    """A weak-current system as written (phase 11, D-080): outlets per panel template name or panel
    id (a panel id wins over its template); head end in panel `head` (default: the root panel)."""

    id: ElementId
    kind: WeakKind
    name: Text | None = None
    head: ElementId | None = None
    outlets: dict[str, Annotated[int, Field(ge=0)]] = {}
    cable: Text | None = None
    outlet_allowance_m: CitedValue | None = None


class WeakCurrent(_Strict):
    systems: list[WeakSystem] = []


class WeakSystemX(_Strict):
    """An expanded weak-current system: head panel resolved, outlets per concrete panel id (spec
    panel order, panels with zero outlets left out)."""

    id: str
    kind: WeakKind
    name: str | None
    head: str
    outlets: dict[str, int]
    cable: str | None
    outlet_allowance_m: CitedValue | None


PlumbingKind = Literal["cold-water", "hot-water", "drainage"]


class PlumbingRiser(_Strict):
    """A plumbing riser as written (phase 13, D-088): fixture counts per panel template name or panel
    id (a panel id wins over its template); fixture types are data pack keys; head = where the riser
    leaves the building service (default: the root panel)."""

    id: ElementId
    kind: PlumbingKind
    name: Text | None = None
    head: ElementId | None = None
    fixtures: dict[str, dict[str, Annotated[int, Field(ge=0)]]] = {}


class Plumbing(_Strict):
    risers: list[PlumbingRiser] = []


class PlumbingRiserX(_Strict):
    """An expanded plumbing riser: head resolved, fixtures per concrete panel id (spec panel order,
    panels without fixtures left out; zero counts dropped)."""

    id: str
    kind: PlumbingKind
    name: str | None
    head: str
    fixtures: dict[str, dict[str, int]]


class Reflectances(_Strict):
    ceiling: Fraction
    wall: Fraction
    floor: Fraction


class Room(_Strict):
    """A room for the lumen method (D-049). Dimensions m; `work_plane_m` above the floor;
    `required_lux` and `maintenance_factor` cite their sources; `luminaire` is a data pack key."""

    id: ElementId
    name: Text
    panel: ElementId | None = None
    length_m: PositiveFloat
    width_m: PositiveFloat
    height_m: PositiveFloat
    work_plane_m: Annotated[float, Field(ge=0)]
    mounting_m: Annotated[float, Field(ge=0)] | None = None
    required_lux: CitedValue
    maintenance_factor: CitedValue
    reflectances: Reflectances
    luminaire: ElementId
    count: Annotated[int, Field(ge=1)] | None = None

    @model_validator(mode="after")
    def _heights(self) -> Self:
        top = self.mounting_m if self.mounting_m is not None else self.height_m
        if top > self.height_m or top <= self.work_plane_m:
            raise fail("room_heights")
        if self.maintenance_factor.value > 1:
            raise fail("room_maintenance_factor")
        return self


class CitedCount(_Strict):
    value: Annotated[int, Field(ge=1)]
    source: Text
    verified: bool = False


class Lightning(_Strict):
    """External lightning protection of a box-shaped building (D-052). The level-dependent values
    (largest mesh width, largest mean down-conductor spacing, least number of down conductors)
    are given by the engineer with their source; no standard table is shipped. `down_conductors`
    and `mesh_m` are the designed values (default: the required count and the largest mesh)."""

    protection_level: Literal["I", "II", "III", "IV"]
    length_m: PositiveFloat
    width_m: PositiveFloat
    height_m: PositiveFloat
    max_mesh_m: CitedValue
    max_down_spacing_m: CitedValue
    min_down_conductors: CitedCount
    down_conductors: Annotated[int, Field(ge=1)] | None = None
    mesh_m: PositiveFloat | None = None
    electrodes: list[ElementId] = []


class SpecFile(_Strict):
    """The spec file as written. Reserved sections are checked by the loader."""

    project: Project
    supply: Supply
    document: Document = Document()
    building: Building | None = None
    site: Site = Site()
    earthing: Earthing = Earthing()
    compensation: Compensation | None = None
    generator: Generator | None = None
    substation: Substation | None = None
    weak_current: WeakCurrent = WeakCurrent()
    plumbing: Plumbing = Plumbing()
    rooms: list[Room] = []
    lightning: Lightning | None = None
    limits: Limits = Limits()
    panel_templates: dict[ElementId, PanelTemplate] = {}
    panels: list[PanelEntry]


class Circuit(_Strict):
    """A concrete circuit with a global id."""

    id: str
    panel_id: str
    kind: CircuitKind
    power_w: float | None = None
    count: int | None = None
    unit_power_w: float | None = None
    phase: Phase | None = None
    length_m: float | None = None
    power_factor: float | None = None
    installation: str | None = None
    cable: CableSpec | None = None
    breaker: BreakerSpec | None = None


class Panel(_Strict):
    """A concrete panel."""

    id: str
    name: str
    parent: str | None
    level: str | None = None
    """Storey id: the panel's own, else its parent's; None without `building`."""
    feeder: Feeder | None
    phases: Literal[1, 3]
    demand_factor: DemandFactor | None = None
    demand_method: str | None = None
    declared_power_w: float | None
    enclosure: str | None = None
    template: str | None = None
    circuits: list[Circuit] = []


LimitOrigin = Literal["profile", "spec"]


class Spec(_Strict):
    """The expanded spec: concrete panels and circuits with stable ids. `limits` holds the spec's
    own limits merged with the rule profile's; `limit_origins` says where each limit key came from."""

    project: Project
    supply: Supply
    document: Document = Document()
    building: Building | None = None
    site: Site = Site()
    earthing: Earthing = Earthing()
    compensation: Compensation | None = None
    generator: Generator | None = None
    substation: Substation | None = None
    weak_current: list[WeakSystemX] = []
    plumbing: list[PlumbingRiserX] = []
    rooms: list[Room] = []
    lightning: Lightning | None = None
    limits: Limits = Limits()
    limit_origins: dict[str, LimitOrigin] = {}
    demand_methods: dict[str, DemandMethod] = {}
    panels: list[Panel]

    @property
    def circuits(self) -> list[Circuit]:
        return [c for p in self.panels for c in p.circuits]

    def panel(self, panel_id: str) -> Panel:
        for p in self.panels:
            if p.id == panel_id:
                return p
        raise KeyError(panel_id)
