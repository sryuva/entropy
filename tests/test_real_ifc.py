"""P1.4: a real-world IFC export (FZK Haus, ArchiCAD 20, public sample from
KIT / ifcwiki.org) through ingestion and the pipeline."""
from pathlib import Path

import pytest

from engine.ingest.loader import load_building
from engine.ingest.resolve import gaps
from engine.pipeline import run_pipeline

IFC = Path(__file__).resolve().parent / "fixtures" / "sample_house.ifc"


def test_real_ifc_parses():
    b = load_building(IFC)
    assert b.name == "Projekt-FZK-Haus"


def test_unknown_city_is_not_guessed():
    b = load_building(IFC)
    assert b.city == ""                      # no silent Delhi default
    from engine.models import resolve_zone
    with pytest.raises(ValueError, match="never guessed"):
        resolve_zone(b.city)


def test_gaps_flow_covers_real_ifc():
    b = load_building(IFC)
    g = {x["parameter"] for x in gaps(b)}
    assert {"roof_u_w_m2k", "wall_u_w_m2k", "wwr_percent"} <= g


def test_pipeline_runs_with_explicit_zone(tmp_path):
    # with an explicit zone (human-supplied), checks run and report NEEDS_DATA
    from engine.models import Building
    import json
    b = load_building(IFC)
    bj = tmp_path / "b.json"
    bj.write_text(json.dumps({"name": b.name, "city": "", "zone": "composite"}))
    res = run_pipeline(bj, workdir=tmp_path, simulate=False)
    total = sum(len(v) for v in res.checks.values())
    needs = sum(1 for v in res.checks.values() for c in v
                if c.verdict.value == "NEEDS_DATA")
    assert total >= 10 and needs >= 8       # honest: no data, no verdicts


# -- Milestone: location + building_type resolvable so an IFC run completes ---
def test_ifc_gaps_include_identity_fields():
    from engine.ingest.resolve import gaps
    b = load_building(IFC)
    params = {g["parameter"] for g in gaps(b)}
    assert "city" in params            # was the blocker: zone can't be guessed
    assert "building_type" in params


def test_identity_resolution_sets_fields_and_requires_source(tmp_path):
    import json
    from engine.ingest.resolve import apply_resolutions
    b = load_building(IFC)
    # value without source is rejected (provenance required, same as any value)
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"resolutions": [
        {"parameter": "city", "value": "delhi", "source": ""}]}))
    with pytest.raises(ValueError, match="source"):
        apply_resolutions(load_building(IFC), bad)
    # with source, city + building_type are set on the building
    good = tmp_path / "good.json"
    good.write_text(json.dumps({"resolutions": [
        {"parameter": "city", "value": "delhi", "source": "site plan"},
        {"parameter": "building_type", "value": "office", "source": "brief"}]}))
    b2, notes = apply_resolutions(load_building(IFC), good)
    assert b2.city == "delhi" and b2.building_type == "office"
    assert len(notes) == 2


# -- unsupported formats refuse with actionable, format-specific guidance -----
def test_unsupported_formats_give_actionable_refusal(tmp_path):
    from engine.ingest.loader import load_building
    cases = {
        "x.rvt": "Export",       # -> IFC export from Revit
        "x.rfa": "IFC",          # -> family carries no building
        "x.pdf": "not guess",    # -> won't OCR-guess dimensions
    }
    for fname, needle in cases.items():
        with pytest.raises(ValueError, match=needle):
            load_building(tmp_path / fname)
