import json

import pytest

from engine.ingest.resolve import apply_resolutions, gaps, write_gap_file
from engine.models import Building


def test_gaps_lists_missing_only(tmp_path):
    b = Building(name="T", city="delhi")
    b.envelope.wall_u_w_m2k = 0.38
    g = {x["parameter"] for x in gaps(b)}
    assert "wall_u_w_m2k" not in g
    assert "roof_u_w_m2k" in g and "lpd_w_m2" in g


def test_resolution_without_source_rejected(tmp_path):
    b = Building(name="T", city="delhi")
    p = tmp_path / "g.json"
    write_gap_file(b, p)
    raw = json.loads(p.read_text())
    raw["resolutions"][0]["value"] = 0.31
    p.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match="no source"):
        apply_resolutions(b, p)


def test_resolution_with_source_applies(tmp_path):
    b = Building(name="T", city="delhi")
    p = tmp_path / "g.json"
    write_gap_file(b, p)
    raw = json.loads(p.read_text())
    for r in raw["resolutions"]:
        if r["parameter"] == "roof_u_w_m2k":
            r["value"] = 0.31
            r["source"] = "Roof construction spec, drawing A-402 rev C"
        if r["parameter"] == "lpd_w_m2":
            r["value"] = 9.84
            r["source"] = "Lighting schedule E-201"
    p.write_text(json.dumps(raw))
    b2, notes = apply_resolutions(b, p)
    assert b2.envelope.roof_u_w_m2k == 0.31
    assert b2.extras["lpd_w_m2"] == 9.84
    assert len(notes) == 2 and "A-402" in notes[0]


def test_unfilled_gaps_stay_needs_data(tmp_path):
    from engine.check.envelope import check_envelope
    from engine.models import Verdict
    b = Building(name="T", city="delhi")
    checks = {c.clause_id: c for c in check_envelope(b)}
    assert checks["roof_u_value"].verdict is Verdict.NEEDS_DATA
