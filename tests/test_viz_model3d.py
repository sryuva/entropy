"""3D viewer integration: renders the geometry Entropy INGESTS, colour-coded
by MEP discipline. Not a generator, not element-level compliance."""
from pathlib import Path

import pytest

from engine.viz.model3d import classify, build_viewer, render_viewer_html

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "sample_house.ifc"


def test_classify_maps_mep_disciplines():
    assert classify("IfcPipeSegment")[0] == "plumbing"
    assert classify("IfcDuctSegment")[0] == "mechanical"
    assert classify("IfcCableSegment")[0] == "electrical"
    assert classify("IfcSprinkler")[0] == "fire"
    assert classify("IfcWallStandardCase")[0] == "architecture"
    assert classify("IfcSpace")[0] == "space"
    assert classify("IfcTotallyMadeUpThing")[0] == "other"   # honest fallback


def test_viewer_is_self_contained_no_external_requests():
    html = render_viewer_html(
        {"meshes": [{"type": "IfcWall", "discipline": "architecture",
                     "color": "#ccc", "verts": [0, 0, 0, 1, 0, 0, 0, 1, 0],
                     "faces": [0, 1, 2]}],
         "counts": {"architecture": 1}, "skipped": 0,
         "bbox": {"min": [0, 0, 0], "max": [1, 1, 1]}},
        title="T")
    # three.js is inlined, not linked
    assert "THREE" in html
    assert "<script src=" not in html          # nothing loaded from a URL
    assert 'src="http' not in html


def test_build_viewer_on_real_ifc(tmp_path):
    try:
        import ifcopenshell  # noqa: F401
    except ImportError:
        pytest.skip("ifcopenshell not installed")
    out = tmp_path / "v.html"
    info = build_viewer(FIXTURE, out, title="FZK")
    assert out.exists() and info["elements"] > 0
    html = out.read_text()
    assert "ENTROPY" in html and "INGESTED MODEL VIEW" in html


def test_summary_panel_carries_honesty_disclaimer():
    html = render_viewer_html(
        {"meshes": [], "counts": {}, "skipped": 0,
         "bbox": {"min": [0, 0, 0], "max": [1, 1, 1]}},
        title="T", summary_lines=["5 pass, 4 deviations"])
    assert "not by pass/fail" in html          # no fake element-level verdicts
    assert "does not claim element-level" in html
