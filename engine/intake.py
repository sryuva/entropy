"""Intake template for manual data entry from drawings.

Pilot reports are delivered by humans reading drawings and transcribing
values into a building JSON. This module generates that blank template from
the pydantic models and the schemas, so the template can never drift from
what the checkers expect. Every value starts as null: the pipeline turns
missing values into NEEDS_DATA, and nobody should ever type a guess.
"""
from __future__ import annotations

import json

from engine.models import (
    SCHEMA_DIR, Building, BuildingEnvelope, BuildingLighting, load_zones,
)


def building_types() -> list[str]:
    schema = json.loads((SCHEMA_DIR / "ecbc" / "lighting.json").read_text())
    types: set[str] = set()
    for clause in schema["clauses"]:
        types.update(clause.get("limits_by_building_type", {}))
    return sorted(types)


def blank_template() -> dict:
    envelope = {f: None for f in BuildingEnvelope.model_fields}
    lighting = {f: None for f in BuildingLighting.model_fields}
    identity = ["name", "city", "building_type", "compliance_level"]
    cities = sorted(load_zones()["cities"])
    return {
        "_instructions": [
            "Fill every value from the drawings and schedules only. Leave "
            "anything you cannot source as null: the report will show it as "
            "NEEDS_DATA. Never estimate or copy from a similar project.",
            "For each value you fill, record the source drawing sheet or "
            "schedule reference in _sources under the same key.",
            f"city must be one of: {', '.join(cities)} "
            "(or leave city as is and set zone explicitly).",
            f"building_type must be one of: {', '.join(building_types())}.",
            "compliance_level is one of: ecbc, ecbc_plus, super_ecbc.",
            "Delete keys starting with _ before archiving; the pipeline "
            "ignores them.",
        ],
        "_sources": {k: "" for k in [*identity, *envelope, *lighting]},
        "name": "",
        "city": "",
        "zone": None,
        "building_type": None,
        "compliance_level": "ecbc",
        "envelope": envelope,
        "lighting": lighting,
    }


def parse_building(data: dict) -> Building:
    """Load intake JSON, dropping the _-prefixed intake-only keys."""
    return Building(**{k: v for k, v in data.items() if not k.startswith("_")})
