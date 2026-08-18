import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from engine.check.envelope import check_envelope
from engine.check.lighting import check_lighting
from engine.cli import main
from engine.ingest.resolve import apply_resolutions, gaps, write_gap_file
from engine.models import Building, Verdict
from engine.report.render import render_html


ROOT = Path(__file__).resolve().parent.parent


def load_example(name: str) -> Building:
    return Building(**json.loads((ROOT / "examples" / name).read_text()))


def all_mvp_checks(building: Building):
    return [*check_envelope(building), *check_lighting(building)]


def test_mvp_checks_envelope_and_lighting_deviation():
    building = load_example("skyline_one.json")
    checks = {c.clause_id: c for c in all_mvp_checks(building)}

    assert checks["roof_u_value"].verdict is Verdict.PASS
    assert checks["interior_lpd_building_area"].verdict is Verdict.FAIL
    assert checks["interior_lpd_building_area"].actual == 9.84


def test_missing_inputs_are_needs_data_not_guessed():
    building = Building(name="Incomplete Office", city="delhi", building_type="office")
    checks = {c.clause_id: c for c in all_mvp_checks(building)}

    assert checks["roof_u_value"].verdict is Verdict.NEEDS_DATA
    assert checks["interior_lpd_building_area"].verdict is Verdict.NEEDS_DATA


def test_shgc_applicability_needs_wwr_data():
    building = Building(name="WWR Missing", city="delhi", building_type="office")
    building.envelope.fenestration_shgc = 0.25

    checks = {c.clause_id: c for c in check_envelope(building)}

    assert checks["fenestration_shgc_wwr_le_40"].verdict is Verdict.NEEDS_DATA
    assert checks["wwr_max"].verdict is Verdict.NEEDS_DATA


def test_gap_flow_resolves_lighting_into_the_lighting_model(tmp_path):
    building = Building(name="Gap Demo", city="delhi", building_type="office")
    params = {g["parameter"] for g in gaps(building)}
    assert "interior_lpd_w_m2" in params
    assert "lpd_w_m2" not in params

    gap_file = tmp_path / "demo.gaps.json"
    write_gap_file(building, gap_file)
    raw = json.loads(gap_file.read_text())
    for row in raw["resolutions"]:
        if row["parameter"] == "interior_lpd_w_m2":
            row["value"] = "8.0"
            row["source"] = "Lighting schedule E-201"
    gap_file.write_text(json.dumps(raw))

    resolved, notes = apply_resolutions(building, gap_file)

    assert notes == ["interior_lpd_w_m2 = 8.0 (source: Lighting schedule E-201)"]
    assert resolved.lighting.interior_lpd_w_m2 == 8.0
    assert check_lighting(resolved)[0].verdict is Verdict.PASS


def test_resolution_requires_source(tmp_path):
    building = Building(name="Gap Demo", city="delhi", building_type="office")
    gap_file = tmp_path / "demo.gaps.json"
    write_gap_file(building, gap_file)
    raw = json.loads(gap_file.read_text())
    raw["resolutions"][0]["value"] = 0.31
    gap_file.write_text(json.dumps(raw))

    with pytest.raises(ValueError, match="no source"):
        apply_resolutions(building, gap_file)


def test_validation_rejects_physically_invalid_inputs():
    with pytest.raises(ValidationError):
        Building(name="Bad", city="delhi", envelope={"roof_u_w_m2k": -0.1})

    with pytest.raises(ValidationError):
        Building(name="Bad", city="delhi", envelope={"wwr_percent": 120})

    with pytest.raises(ValidationError):
        Building(name="Bad", city="delhi", envelope={"fenestration_shgc": 1.2})

    with pytest.raises(ValidationError):
        Building(name="Bad", city="delhi", zone="compoiste")


def test_html_report_contains_same_mvp_markers():
    building = load_example("skyline_one.json")
    html = render_html(building, all_mvp_checks(building))

    assert "DRAFT - NOT FOR SUBMISSION" in html
    assert "ECBC 2017 6.3.2" in html
    assert "FAIL" in html
    assert "does not replace" in html


def test_cli_check_writes_text_and_html(tmp_path):
    text = tmp_path / "report.txt"
    html = tmp_path / "report.html"

    assert main([
        "check", str(ROOT / "examples" / "skyline_one.json"),
        "--out", str(text),
        "--html", str(html),
    ]) == 0

    assert "ECBC 2017 6.3.2" in text.read_text()
    assert "FAIL" in text.read_text()
    assert "ECBC 2017 6.3.2" in html.read_text()


def test_cli_template_and_gaps(tmp_path):
    intake = tmp_path / "intake.json"
    gaps_file = tmp_path / "intake.gaps.json"

    assert main(["template", "--out", str(intake)]) == 0
    raw = json.loads(intake.read_text())
    raw["name"] = "Template Demo"
    raw["city"] = "delhi"
    raw["building_type"] = "office"
    intake.write_text(json.dumps(raw))

    assert main(["gaps", str(intake), "--out", str(gaps_file)]) == 0
    gap_params = {g["parameter"] for g in json.loads(gaps_file.read_text())["resolutions"]}

    assert "roof_u_w_m2k" in gap_params
    assert "interior_lpd_w_m2" in gap_params
