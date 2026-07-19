"""Golden fixture for Chapter 6 lighting (building area method).

Expected verdicts are hand-derived against schema/ecbc/lighting.json v0.1.0.
If any of these expectations change, a human must re-derive them against the
schema by hand before updating the test.
"""
import json
from pathlib import Path

import pytest

from engine.check.lighting import check_lighting
from engine.models import Building, ComplianceLevel, Verdict

FIXTURE = Path(__file__).resolve().parent.parent / "examples" / "sample_building.json"


def _building() -> Building:
    return Building(**json.loads(FIXTURE.read_text()))


def test_lpd_within_limit_passes():
    by_id = {c.clause_id: c for c in check_lighting(_building())}
    check = by_id["interior_lpd_building_area"]
    # hand-derived: office, ecbc level -> Table 6-1 limit 9.5; actual 8.9
    assert check.verdict is Verdict.PASS
    assert check.limit == 9.5
    assert check.table_ref == "Table 6-1"


def test_lpd_above_limit_fails():
    building = _building()
    building.lighting.interior_lpd_w_m2 = 10.1      # above 9.5 office limit
    by_id = {c.clause_id: c for c in check_lighting(building)}
    assert by_id["interior_lpd_building_area"].verdict is Verdict.FAIL


def test_stricter_level_uses_its_own_table():
    building = _building()
    building.compliance_level = ComplianceLevel.SUPER_ECBC
    by_id = {c.clause_id: c for c in check_lighting(building)}
    check = by_id["interior_lpd_building_area"]
    # hand-derived: office, super_ecbc -> Table 6-3 limit 5.0; actual 8.9
    assert check.limit == 5.0
    assert check.table_ref == "Table 6-3"
    assert check.verdict is Verdict.FAIL


def test_missing_lpd_never_passes():
    building = _building()
    building.lighting.interior_lpd_w_m2 = None
    by_id = {c.clause_id: c for c in check_lighting(building)}
    assert by_id["interior_lpd_building_area"].verdict is Verdict.NEEDS_DATA


def test_missing_building_type_never_passes():
    building = _building()
    building.building_type = None
    by_id = {c.clause_id: c for c in check_lighting(building)}
    check = by_id["interior_lpd_building_area"]
    assert check.verdict is Verdict.NEEDS_DATA
    assert check.limit is None


def test_unknown_building_type_is_an_error_not_a_guess():
    building = _building()
    building.building_type = "spaceport"
    with pytest.raises(KeyError):
        check_lighting(building)
