"""DXF/DWG ingestion (Milestone 4 P2).

Fixtures are synthesized in-test with ezdxf - no client drawing is committed
(CLAUDE.md rule 6). The DWG path depends on an external ODA File Converter that
CI does not have, so we test its *absence* behaviour by pointing the locator at
nothing; the real DWG->DXF conversion is validated by hand on real files.
"""
from pathlib import Path

import pytest

ezdxf = pytest.importorskip("ezdxf")

from engine.ingest.dxf import dxf_inventory, dwg_to_dxf, load_dxf
from engine.ingest.loader import load_building
from engine.ingest.resolve import gaps


def _make_dxf(path: Path) -> Path:
    """A tiny building-ish drawing: walls, glazing, a door, on AIA layers."""
    doc = ezdxf.new(setup=True)
    doc.units = 4  # mm
    for lyr in ("A-WALL-PLST", "A-GLAZ", "A-DOOR-SWING", "A-ANNO-TEXT"):
        doc.layers.add(lyr)
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (5000, 0), (5000, 4000), (0, 4000), (0, 0)],
                       dxfattribs={"layer": "A-WALL-PLST"})
    msp.add_line((1000, 0), (2500, 0), dxfattribs={"layer": "A-GLAZ"})
    msp.add_arc((4000, 0), 900, 0, 90, dxfattribs={"layer": "A-DOOR-SWING"})
    msp.add_text("BEDROOM", dxfattribs={"layer": "A-ANNO-TEXT"})
    doc.saveas(path)
    return path


def test_dxf_parses_and_names_from_file(tmp_path):
    dxf = _make_dxf(tmp_path / "villa_unit.dxf")
    b = load_building(dxf)
    assert b.name == "villa_unit"


def test_dxf_city_is_not_guessed(tmp_path):
    dxf = _make_dxf(tmp_path / "unit.dxf")
    b = load_building(dxf)
    assert b.city == ""                        # no silent default; -> NEEDS_DATA
    from engine.models import resolve_zone
    with pytest.raises(ValueError, match="never guessed"):
        resolve_zone(b.city)


def test_dxf_gaps_cover_identity_and_envelope(tmp_path):
    dxf = _make_dxf(tmp_path / "unit.dxf")
    params = {g["parameter"] for g in gaps(load_building(dxf))}
    # geometry present in the DXF is NOT auto-consumed: WWR is still a gap.
    assert {"city", "building_type", "wwr_percent", "wall_u_w_m2k"} <= params


def test_inventory_flags_envelope_layers_without_measuring(tmp_path):
    dxf = _make_dxf(tmp_path / "unit.dxf")
    doc = ezdxf.readfile(str(dxf))
    inv = dxf_inventory(doc)
    assert inv["units"] == "mm"
    assert inv["entity_count"] == 4
    assert "wall" in inv["envelope_layers"]
    assert "glazing" in inv["envelope_layers"]
    # inventory reports layers, never a derived compliance number
    assert "wwr_percent" not in inv and "wall_u_w_m2k" not in inv


def test_recover_mode_handles_imperfect_dxf(tmp_path):
    # a DXF missing its trailing EOF (the exact LibreDWG failure) still loads
    dxf = _make_dxf(tmp_path / "unit.dxf")
    text = dxf.read_text(errors="ignore")
    dxf.write_text(text.replace("\nEOF\n", "\n"))   # strip EOF marker
    b = load_building(dxf)
    assert b.name == "unit"


def test_dwg_without_oda_gives_actionable_error(tmp_path, monkeypatch):
    monkeypatch.setattr("engine.ingest.dxf.find_oda_converter", lambda: None)
    fake_dwg = tmp_path / "plan.dwg"
    fake_dwg.write_bytes(b"not really a dwg")
    with pytest.raises(RuntimeError, match="ODA File Converter"):
        dwg_to_dxf(fake_dwg, tmp_path / "out")


def test_pipeline_runs_from_dxf_with_explicit_zone(tmp_path):
    import json
    from engine.pipeline import run_pipeline
    dxf = _make_dxf(tmp_path / "unit.dxf")
    load_building(dxf)                          # exercises the DXF read path
    # a human-supplied zone lets checks run and honestly report NEEDS_DATA
    bj = tmp_path / "b.json"
    bj.write_text(json.dumps({"name": "unit", "city": "", "zone": "composite"}))
    res = run_pipeline(bj, workdir=tmp_path, simulate=False)
    needs = sum(1 for v in res.checks.values() for c in v
                if c.verdict.value == "NEEDS_DATA")
    assert needs >= 8
