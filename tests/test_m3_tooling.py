"""Milestone 3 P0: reviewer CLI, 2-person verification, quote ingestion."""
import json
from pathlib import Path

import pytest

from costdb.ingest import apply_quote
from engine.verify_schema import verify_clause


# -- review CLI (via main) --------------------------------------------------
def _cli(args):
    from engine.cli import main
    return main(args)


def test_review_full_stamp_path(tmp_path, capsys):
    rec = tmp_path / "r.json"
    assert _cli(["review", str(rec), "--project", "T1",
                 "--assign", "S. Kulkarni", "--licence", "PE-0117"]) == 0
    assert _cli(["review", str(rec), "--start", "--actor", "pipeline"]) == 0
    assert _cli(["review", str(rec), "--stamp", "--actor", "S. Kulkarni",
                 "--note", "clauses ok"]) == 0
    assert _cli(["review", str(rec), "--deliver", "--actor", "ops"]) == 0
    data = json.loads(rec.read_text())
    assert data["state"] == "DELIVERED"


def test_review_wrong_engineer_rejected(tmp_path, capsys):
    rec = tmp_path / "r.json"
    _cli(["review", str(rec), "--project", "T2", "--assign", "S. Kulkarni"])
    _cli(["review", str(rec), "--start", "--actor", "pipeline"])
    assert _cli(["review", str(rec), "--stamp", "--actor", "intern"]) == 1
    out = capsys.readouterr().out
    assert "REFUSED" in out
    assert json.loads(rec.read_text())["state"] == "IN_REVIEW"


def test_review_changes_requested_bumps_revision(tmp_path):
    rec = tmp_path / "r.json"
    _cli(["review", str(rec), "--project", "T3", "--assign", "S. Kulkarni"])
    _cli(["review", str(rec), "--start", "--actor", "pipeline"])
    _cli(["review", str(rec), "--request-changes", "--actor", "S. Kulkarni",
          "--note", "fix 5.2.3"])
    data = json.loads(rec.read_text())
    assert data["state"] == "DRAFT" and data["revision"] == 2


# -- verify-schema ------------------------------------------------------------
def _schema(tmp_path):
    p = tmp_path / "chapter.json"
    p.write_text(json.dumps({
        "source": "ECBC 2017 (BEE)",
        "clauses": [{"id": "c1", "clause": "4.3.1", "table": "Table 4-1",
                     "verified": False}],
    }))
    return p


def test_verify_needs_two_distinct_people(tmp_path):
    p = _schema(tmp_path)
    r1 = verify_clause(p, "c1", "Mithielesh Babu", "ECBC 2017 Table 4-1")
    assert r1["verified"] is False and r1["verifiers"] == 1
    with pytest.raises(ValueError, match="different person"):
        verify_clause(p, "c1", "mithielesh babu", "ECBC 2017 Table 4-1")
    r2 = verify_clause(p, "c1", "Harshit Saini", "ECBC 2017 Table 4-1")
    assert r2["verified"] is True
    data = json.loads(p.read_text())
    assert data["clauses"][0]["verified"] is True
    assert len(data["clauses"][0]["verification_log"]) == 2


def test_verify_requires_source_statement(tmp_path):
    p = _schema(tmp_path)
    with pytest.raises(ValueError, match="source document"):
        verify_clause(p, "c1", "Someone", "")


# -- quote ingestion ----------------------------------------------------------
def _db(tmp_path):
    p = tmp_path / "db.jsonl"
    p.write_text(json.dumps({
        "sku_id": "ENT-TEST-000001", "category": "hvac.fans",
        "description": "[SIMULATED] hvac.fans component variant 1",
        "unit": "no", "spec_ref": "", "price_inr": 12340.0,
        "price_region": "ncr", "price_status": "simulated",
        "source": "", "as_of": "2026-07-19",
    }) + "\n")
    return p


def test_quote_replaces_simulated(tmp_path):
    p = _db(tmp_path)
    rec = apply_quote(p, "ENT-TEST-000001", 84500,
                      "Vendor quote VQ-2026-041, 2026-07-18", region="pune")
    assert rec["price_status"] == "quoted"
    assert rec["price_inr"] == 84500
    assert not rec["description"].startswith("[SIMULATED]")
    on_disk = json.loads(p.read_text().strip())
    assert on_disk["source"].startswith("Vendor quote")


def test_quote_without_source_refused(tmp_path):
    p = _db(tmp_path)
    with pytest.raises(ValueError, match="source"):
        apply_quote(p, "ENT-TEST-000001", 84500, "   ")


# -- EPI sanity bands ---------------------------------------------------------
def test_sanity_band_office_and_retail():
    from engine.simulate.benchmarks import sanity_check
    assert sanity_check(166.3, "office")["status"] == "in_band"
    assert sanity_check(183.4, "standalone_retail")["status"] == "in_band"
    assert sanity_check(20.0, "office")["status"] == "OUT_OF_BAND"
    assert sanity_check(150.0, "hospital")["status"] == "no_band"


# -- multi-zone model ---------------------------------------------------------
def test_multizone_declares_its_simplifications():
    from engine.simulate.idf_builder import MULTIZONE_ASSUMPTIONS
    assert "adiabatic" in MULTIZONE_ASSUMPTIONS["interzone_walls"]
    assert MULTIZONE_ASSUMPTIONS["perimeter_depth_m"] > 0


def test_multizone_refuses_plate_too_small(tmp_path):
    import json
    from engine.models import Building
    from engine.simulate.idf_builder import build_idf_multizone
    from engine.simulate.runner import SimulationNotAvailable
    b = Building(**json.loads(
        (Path(__file__).resolve().parent.parent / "examples" / "skyline_one.json").read_text()))
    try:
        with pytest.raises(ValueError, match="too small"):
            build_idf_multizone(b, tmp_path, floor_area_m2=40.0)
    except SimulationNotAvailable:
        pytest.skip("EnergyPlus not installed")


# -- HTML report --------------------------------------------------------------
def test_html_report_matches_text_honesty(tmp_path):
    """HTML must carry the same honesty markers as the text report and add
    no data of its own."""
    from engine.pipeline import run_pipeline
    from engine.report.html_report import render_html
    root = Path(__file__).resolve().parent.parent
    res = run_pipeline(root / "examples" / "skyline_one.json",
                       boq=root / "examples" / "skyline_one.boq.json",
                       costdb_file=root / "costdb" / "seed" / "seed.jsonl",
                       workdir=tmp_path, simulate=False)
    h = render_html(res)
    assert "DRAFT - NOT FOR SUBMISSION" in h
    assert "WITHHELD" in h
    assert "ECBC 2017 4.3.1" in h
    assert "pending 2-person verification" in h
    assert "does not replace" in h            # engineer disclaimer
