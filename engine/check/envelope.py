"""ECBC 2017 Chapter 4 (Building Envelope) deterministic checker.

Rules come exclusively from schema/ecbc/envelope.json. This module contains
no compliance numbers of its own and no LLM calls - it is a pure function of
(building, schema).
"""
from __future__ import annotations

import json

from engine.models import (
    SCHEMA_DIR, Building, ClauseCheck, Verdict, resolve_zone,
)


def _limit_for(clause: dict, zone: str, level: str) -> float | None:
    limits = clause["limits"]
    per_zone = limits.get(zone) or limits.get("all_zones")
    if per_zone is None:
        return None
    return per_zone.get(level)


def _applies(clause: dict, building: Building) -> bool | None:
    cond = clause.get("applies_if")
    if not cond:
        return True
    for param, tests in cond.items():
        actual = getattr(building.envelope, param, None)
        if actual is None:
            return None  # applicability itself needs data
        for op, threshold in tests.items():
            if op == "<=" and not actual <= threshold:
                return False
            if op == ">" and not actual > threshold:
                return False
    return True


def check_envelope(building: Building) -> list[ClauseCheck]:
    schema = json.loads((SCHEMA_DIR / "ecbc" / "envelope.json").read_text())
    zone = building.zone or resolve_zone(building.city)
    level = building.compliance_level.value

    results: list[ClauseCheck] = []
    for clause in schema["clauses"]:
        applies = _applies(clause, building)
        if applies is False:
            verdict, limit, actual = Verdict.NOT_APPLICABLE, None, None
        else:
            limit = _limit_for(clause, zone, level)
            actual = getattr(building.envelope, clause["parameter"], None)
            if limit is None:
                verdict = Verdict.NOT_APPLICABLE
            elif applies is None:
                verdict = Verdict.NEEDS_DATA
            elif actual is None:
                verdict = Verdict.NEEDS_DATA
            else:
                assert clause["operator"] == "<=", "only <= implemented in v0"
                verdict = Verdict.PASS if actual <= limit else Verdict.FAIL

        results.append(ClauseCheck(
            clause_id=clause["id"],
            clause_ref=f"ECBC 2017 {clause['clause']}",
            table_ref=clause.get("table"),
            description=clause["description"],
            zone=zone,
            parameter=clause["parameter"],
            unit=clause["unit"],
            limit=limit,
            actual=actual,
            verdict=verdict,
            schema_verified=clause.get("verified", False),
        ))
    return results
