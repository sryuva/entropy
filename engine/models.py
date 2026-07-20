"""Core data models. Deterministic types only - no LLM output enters these
without validation."""
from __future__ import annotations

from enum import Enum
from pathlib import Path
import json

from pydantic import BaseModel, Field

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schema"


class ComplianceLevel(str, Enum):
    ECBC = "ecbc"
    ECBC_PLUS = "ecbc_plus"
    SUPER_ECBC = "super_ecbc"


class Verdict(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    NEEDS_DATA = "NEEDS_DATA"       # input missing - never guessed
    NOT_APPLICABLE = "N/A"


class BuildingEnvelope(BaseModel):
    """Envelope parameters as extracted from drawings/schedules.

    Every field is optional: a missing value must surface as NEEDS_DATA in
    the report, never be silently defaulted.
    """
    roof_u_w_m2k: float | None = None
    wall_u_w_m2k: float | None = None
    fenestration_u_w_m2k: float | None = None
    fenestration_shgc: float | None = None
    wwr_percent: float | None = None
    srr_percent: float | None = None


class BuildingLighting(BaseModel):
    """Lighting parameters as extracted from drawings/schedules.

    interior_lpd_w_m2 is the installed interior lighting power divided by
    gross lighted carpet area (ECBC 2017 6.3.4), computed upstream.
    """
    interior_lpd_w_m2: float | None = None


class Building(BaseModel):
    name: str
    city: str
    zone: str | None = None          # resolved from schema/zones.json if absent
    building_type: str | None = None  # slug per schema/ecbc/lighting.json
    compliance_level: ComplianceLevel = ComplianceLevel.ECBC
    envelope: BuildingEnvelope = Field(default_factory=BuildingEnvelope)
    extras: dict | None = None   # non-envelope parameters (hvac, lighting inputs)
    lighting: BuildingLighting = Field(default_factory=BuildingLighting)


class ClauseCheck(BaseModel):
    """One auditable line of the compliance report."""
    clause_id: str
    clause_ref: str                  # e.g. "ECBC 2017 4.3.1"
    table_ref: str | None = None
    description: str
    zone: str
    parameter: str
    unit: str
    limit: float | None
    actual: float | None
    verdict: Verdict
    schema_verified: bool            # False until 2-person verification

    def line(self) -> str:
        lim = f"{self.limit:g} {self.unit}" if self.limit is not None else "-"
        act = f"{self.actual:g}" if self.actual is not None else "missing"
        flag = "" if self.schema_verified else "  [schema value pending verification]"
        return (f"{self.clause_ref:<18} {self.description:<55} "
                f"limit {lim:<14} actual {act:<10} {self.verdict.value}{flag}")


def load_zones() -> dict:
    return json.loads((SCHEMA_DIR / "zones.json").read_text())


def resolve_zone(city: str) -> str:
    if not city or not city.strip():
        raise ValueError(
            "City is unknown (not present in the drawing file). Set 'city' in "
            "the building JSON or pass an explicit zone - the climate zone "
            "selects code limits and weather, and is never guessed."
        )
    zones = load_zones()
    entry = zones["cities"].get(city.strip().lower())
    if entry is None:
        raise KeyError(
            f"City '{city}' not in schema/zones.json - add it (with verification) "
            "or pass an explicit zone."
        )
    return entry["zone"]
