"""Golden fixture: hand-checkable building with known expected verdicts.

If any of these expectations change, a human must re-derive them against
schema/ecbc/envelope.json by hand before updating the test.
"""
import json
from pathlib import Path

from engine.check.envelope import check_envelope
from engine.models import Building, Verdict

FIXTURE = Path(__file__).resolve().parent.parent / "examples" / "sample_building.json"


def _checks():
    building = Building(**json.loads(FIXTURE.read_text()))
    return {c.clause_id: c for c in check_envelope(building)}


def test_zone_resolution():
    building = Building(**json.loads(FIXTURE.read_text()))
    checks = check_envelope(building)
    assert all(c.zone == "composite" for c in checks)  # delhi -> composite


def test_expected_verdicts():
    by_id = _checks()
    # hand-derived against schema v0.1.0 (ECBC level, composite zone):
    assert by_id["roof_u_value"].verdict is Verdict.PASS            # 0.31 <= 0.33
    assert by_id["wall_u_value"].verdict is Verdict.PASS            # 0.38 <= 0.40
    assert by_id["fenestration_u_value"].verdict is Verdict.PASS    # 2.8  <= 3.00
    assert by_id["fenestration_shgc_wwr_le_40"].verdict is Verdict.PASS  # 0.25 <= 0.27
    assert by_id["wwr_max"].verdict is Verdict.PASS                 # 32   <= 40
    assert by_id["skylight_ratio_max"].verdict is Verdict.NEEDS_DATA  # srr missing


def test_failure_is_detected():
    building = Building(**json.loads(FIXTURE.read_text()))
    building.envelope.wall_u_w_m2k = 0.55          # above 0.40 composite limit
    by_id = {c.clause_id: c for c in check_envelope(building)}
    assert by_id["wall_u_value"].verdict is Verdict.FAIL


def test_missing_data_never_passes():
    building = Building(**json.loads(FIXTURE.read_text()))
    building.envelope.roof_u_w_m2k = None
    by_id = {c.clause_id: c for c in check_envelope(building)}
    assert by_id["roof_u_value"].verdict is Verdict.NEEDS_DATA
