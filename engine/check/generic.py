"""Generic clause checker shared by all ECBC chapters.

Rules come exclusively from schema JSON. Supports operators <=, >=, ==.
State overlays (schema/states/*.json) are applied before checking.
"""
from __future__ import annotations

import json

from engine.models import SCHEMA_DIR, Building, ClauseCheck, Verdict, resolve_zone

_OPS = {
    "<=": lambda actual, limit: actual <= limit,
    ">=": lambda actual, limit: actual >= limit,
    "==": lambda actual, limit: actual == limit,
}


def _load_state_overlay(state: str | None) -> dict:
    if not state:
        return {}
    path = SCHEMA_DIR / "states" / f"{state.strip().lower()}.json"
    if not path.exists():
        raise KeyError(
            f"No state overlay for '{state}'. Add schema/states/{state}.json "
            "(structure per schema/states/README.md) or omit the state."
        )
    return json.loads(path.read_text())


def _apply_overlay(clauses: list[dict], overlay: dict) -> list[dict]:
    overrides = {o["match"]: o for o in overlay.get("overrides", [])}
    out = []
    for clause in clauses:
        if clause["id"] in overrides:
            merged = {**clause, **overrides[clause["id"]].get("patch", {})}
            merged["verified"] = False  # overlay always re-verifies
            out.append(merged)
        else:
            out.append(clause)
    out.extend(overlay.get("additional_clauses", []))
    return out


def check_chapter(building: Building, chapter_file: str,
                  state: str | None = None) -> list[ClauseCheck]:
    schema = json.loads((SCHEMA_DIR / "ecbc" / chapter_file).read_text())
    clauses = _apply_overlay(schema["clauses"], _load_state_overlay(state))
    zone = building.zone or resolve_zone(building.city)
    level = building.compliance_level.value

    results: list[ClauseCheck] = []
    for clause in clauses:
        limits = clause["limits"]
        per_zone = limits.get(zone) or limits.get("all_zones")
        limit = per_zone.get(level) if per_zone else None
        actual = getattr(building.envelope, clause["parameter"], None)
        if actual is None:
            actual = (building.extras or {}).get(clause["parameter"])

        if limit is None:
            verdict = Verdict.NOT_APPLICABLE
        elif actual is None:
            verdict = Verdict.NEEDS_DATA
        else:
            verdict = Verdict.PASS if _OPS[clause["operator"]](actual, limit) else Verdict.FAIL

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


def check_hvac(building: Building, state: str | None = None) -> list[ClauseCheck]:
    return check_chapter(building, "hvac.json", state=state)
