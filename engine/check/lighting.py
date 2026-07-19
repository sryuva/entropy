"""ECBC 2017 Chapter 6 (Lighting and Controls) deterministic checker.

Building area method (6.3.2): the LPD limit depends on building type and
compliance level, not climate zone. Rules come exclusively from
schema/ecbc/lighting.json - this module contains no compliance numbers and
no LLM calls; it is a pure function of (building, schema).
"""
from __future__ import annotations

import json

from engine.models import (
    SCHEMA_DIR, Building, ClauseCheck, Verdict, resolve_zone,
)


def check_lighting(building: Building) -> list[ClauseCheck]:
    schema = json.loads((SCHEMA_DIR / "ecbc" / "lighting.json").read_text())
    zone = building.zone or resolve_zone(building.city)
    level = building.compliance_level.value

    results: list[ClauseCheck] = []
    for clause in schema["clauses"]:
        by_type = clause["limits_by_building_type"]
        btype = building.building_type
        if btype is not None and btype not in by_type:
            raise KeyError(
                f"Building type '{btype}' not in schema/ecbc/lighting.json - "
                "add it (with verification) or use a listed type."
            )
        limit = by_type[btype].get(level) if btype is not None else None
        actual = getattr(building.lighting, clause["parameter"], None)

        # missing building type or missing LPD both mean we cannot conclude
        if btype is None or actual is None:
            verdict = Verdict.NEEDS_DATA
        else:
            assert clause["operator"] == "<=", "only <= implemented in v0"
            verdict = Verdict.PASS if actual <= limit else Verdict.FAIL

        desc = clause["description"]
        if btype is not None:
            desc = f"{desc} [{btype}]"
        results.append(ClauseCheck(
            clause_id=clause["id"],
            clause_ref=f"ECBC 2017 {clause['clause']}",
            table_ref=clause["tables"].get(level),
            description=desc,
            zone=zone,
            parameter=clause["parameter"],
            unit=clause["unit"],
            limit=limit,
            actual=actual,
            verdict=verdict,
            schema_verified=clause.get("verified", False),
        ))
    return results
