# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Data pack model: table data with source, license and verified flag (data/README.md).

Units: cross-section mm2, current A, resistance and reactance ohm/km.
"""

from __future__ import annotations

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ampergate.i18n.errors import fail

Key = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]*$", max_length=64)]


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PackHeader(_M):
    name: Key
    version: Annotated[str, Field(min_length=1)]
    source: Annotated[str, Field(min_length=1)]
    license: Annotated[str, Field(min_length=1)]
    verified: bool
    illustrative: bool


class InstallationMethod(_M):
    description: Annotated[str, Field(min_length=1)]


class CableSize(_M):
    mm2: Annotated[float, Field(gt=0)]
    r_ohm_per_km: Annotated[float, Field(gt=0)]
    x_ohm_per_km: Annotated[float, Field(ge=0)] | None = None
    ampacity_a: dict[Key, Annotated[float, Field(gt=0)]]


class CableType(_M):
    description: Annotated[str, Field(min_length=1)]
    conductor: Literal["cu", "al"]
    insulation: Annotated[str, Field(min_length=1)]
    cores: Annotated[int, Field(ge=1)]
    sizes: Annotated[list[CableSize], Field(min_length=1)]

    @model_validator(mode="after")
    def _ascending(self) -> Self:
        mm2 = [s.mm2 for s in self.sizes]
        if mm2 != sorted(set(mm2)):
            raise fail("pack_sizes_order")
        return self


class BreakerSeries(_M):
    description: Annotated[str, Field(min_length=1)]
    curve: Annotated[str, Field(min_length=1)]
    poles: Annotated[list[Literal[1, 2, 3, 4]], Field(min_length=1)]
    rated_a: Annotated[list[Annotated[float, Field(gt=0)]], Field(min_length=1)]
    breaking_ka: Annotated[float, Field(gt=0)] | None = None
    instant_trip_x: Annotated[float, Field(gt=0)] | None = None  # upper limit of instantaneous trip, x rated current

    @model_validator(mode="after")
    def _ascending(self) -> Self:
        if self.rated_a != sorted(set(self.rated_a)):
            raise fail("pack_ratings_order")
        return self


class CapacitorSeries(_M):
    """Capacitor bank steps: unit step sizes (var) and the most steps one bank can switch."""

    description: Annotated[str, Field(min_length=1)]
    step_var: Annotated[list[Annotated[float, Field(gt=0)]], Field(min_length=1)]
    max_steps: Annotated[int, Field(ge=1, le=12)]


class CapacitorTables(_M):
    capacitor_series: dict[Key, CapacitorSeries]


UfPoint = Annotated[list[Annotated[float, Field(gt=0)]], Field(min_length=2, max_length=2)]


class UfTable(_M):
    """Utilisation factors by room index for one reflectance combination (ceiling, wall, floor)."""

    reflectances: Annotated[list[Annotated[float, Field(ge=0, le=1)]], Field(min_length=3, max_length=3)]
    points: Annotated[
        list[Annotated[list[Annotated[float, Field(gt=0)]], Field(min_length=2, max_length=2)]], Field(min_length=1)
    ]


class LuminaireType(_M):
    description: Annotated[str, Field(min_length=1)]
    flux_lm: Annotated[float, Field(gt=0)]
    power_w: Annotated[float, Field(gt=0)]
    utilisation: UfTable


class DeviceModules(_M):
    """DIN-rail module widths (one module = 17.5 mm in the usual convention) by number of poles."""

    breaker: dict[str, Annotated[int, Field(ge=1)]]
    meter: dict[str, Annotated[int, Field(ge=1)]]


class ModuleTables(_M):
    device_modules: DeviceModules


class Enclosure(_M):
    description: Annotated[str, Field(min_length=1)]
    rows: Annotated[int, Field(ge=1)]
    modules_per_row: Annotated[int, Field(ge=1)]
    mounting: Literal["surface", "flush"]
    ip: Annotated[str, Field(min_length=1)]
    max_dissipation_w: Annotated[float, Field(gt=0)] | None = None
    """Heat the enclosure can dissipate (catalogue value), for the phase 8 heat-loss check."""


class Device(_M):
    """A catalogue device for main-panel design (phase 8, D-065). One row per catalogue entry;
    `source` names the catalogue (document, year, page or table)."""

    vendor: Annotated[str, Field(min_length=1)]
    series: Annotated[str, Field(min_length=1)]
    kind: Literal["mccb", "mcb", "switch-disconnector", "busbar", "enclosure"]
    rated_a: Annotated[float, Field(gt=0)]
    poles: Annotated[int, Field(ge=1, le=4)]
    breaking_ka: Annotated[float, Field(gt=0)] | None = None
    width_mm: Annotated[float, Field(gt=0)]
    height_mm: Annotated[float, Field(gt=0)]
    depth_mm: Annotated[float, Field(gt=0)]
    loss_w_per_pole: Annotated[float, Field(ge=0)] | None = None
    """Power loss per pole at rated current (catalogue value)."""
    source: Annotated[str, Field(min_length=1)]
    verified: bool = False


class DeviceTables(_M):
    devices: dict[Key, Device]


class Busbar(_M):
    """A busbar size with its rated current (phase 8 step 03); source per row."""

    material: Literal["cu", "al"]
    width_mm: Annotated[float, Field(gt=0)]
    thickness_mm: Annotated[float, Field(gt=0)]
    rated_a: Annotated[float, Field(gt=0)]
    source: Annotated[str, Field(min_length=1)]
    verified: bool = False


class BusbarTables(_M):
    busbars: dict[Key, Busbar]


class GeneratorSet(_M):
    """A generator set (phase 10, D-075): rated apparent power at its rated power factor, the rating
    kind, and optionally the motor-start kVA the maker gives with its voltage dip; source per row."""

    vendor: Annotated[str, Field(min_length=1)]
    rated_kva: Annotated[float, Field(gt=0)]
    rated_power_factor: Annotated[float, Field(gt=0, le=1)]
    rating: Literal["standby", "prime"]
    motor_start_kva: Annotated[float, Field(gt=0)] | None = None
    dip_pct: Annotated[float, Field(gt=0, lt=100)] | None = None
    source: Annotated[str, Field(min_length=1)]
    verified: bool = False


class GeneratorTables(_M):
    generator_sets: dict[Key, GeneratorSet]


class FixtureType(_M):
    """A plumbing fixture type (phase 13, D-088): units it adds to a supply riser and to a drainage
    riser; source per row."""

    supply_units: Annotated[float, Field(ge=0)]
    drainage_units: Annotated[float, Field(ge=0)]
    source: Annotated[str, Field(min_length=1)]
    verified: bool = False


class PipeStep(_M):
    """Smallest pipe size step: nominal size DN covers up to max_units cumulative units."""

    dn: Annotated[int, Field(gt=0)]
    max_units: Annotated[float, Field(gt=0)]
    source: Annotated[str, Field(min_length=1)]
    verified: bool = False


class PlumbingTables(_M):
    fixture_types: dict[Key, FixtureType]
    pipe_steps: dict[Literal["supply", "drainage"], list[PipeStep]]

    @model_validator(mode="after")
    def _ascending(self) -> Self:
        for steps in self.pipe_steps.values():
            if [s.max_units for s in steps] != sorted({s.max_units for s in steps}):
                raise ValueError("pipe_steps: max_units must rise strictly")
        return self


class EnclosureTables(_M):
    enclosures: dict[Key, Enclosure]


class LuminaireTables(_M):
    luminaire_types: dict[Key, LuminaireType]


class CableTables(_M):
    installation_methods: dict[Key, InstallationMethod]
    cable_types: dict[Key, CableType]


class BreakerTables(_M):
    breaker_series: dict[Key, BreakerSeries]


class DataPack(_M):
    header: PackHeader
    installation_methods: dict[str, InstallationMethod] = {}
    cable_types: dict[str, CableType] = {}
    breaker_series: dict[str, BreakerSeries] = {}
    capacitor_series: dict[str, CapacitorSeries] = {}
    luminaire_types: dict[str, LuminaireType] = {}
    device_modules: DeviceModules | None = None
    enclosures: dict[str, Enclosure] = {}
    devices: dict[str, Device] = {}
    busbars: dict[str, Busbar] = {}
    generator_sets: dict[str, GeneratorSet] = {}
    plumbing: PlumbingTables | None = None

    @model_validator(mode="after")
    def _methods(self) -> Self:
        for name, cable in self.cable_types.items():
            for size in cable.sizes:
                unknown = sorted(set(size.ampacity_a) - set(self.installation_methods))
                if unknown:
                    raise fail("pack_unknown_method", cable=name, mm2=size.mm2, methods=unknown)
        return self

    def status(self) -> Literal["illustrative", "unverified", "verified"]:
        """Short provenance label: illustrative / unverified / verified."""
        if self.header.illustrative:
            return "illustrative"
        return "verified" if self.header.verified else "unverified"
