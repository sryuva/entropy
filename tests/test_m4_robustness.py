"""Milestone 4 robustness fixes, both found by running the pipeline on a real
downloaded IFC (a SketchUp export whose building name contained a comma)."""
import json
from pathlib import Path

import pytest

from engine.simulate.idf_builder import _idf_safe

DATA = json.loads((Path(__file__).resolve().parent.parent /
                   "examples" / "skyline_one.json").read_text())


# -- Fix 1: IDF string sanitisation -----------------------------------------
def test_idf_safe_strips_delimiters():
    # comma/semicolon/! corrupt the comma-delimited IDF format
    assert "," not in _idf_safe("Single-family house (IFC demo, PCERT sample)")
    assert ";" not in _idf_safe("a;b")
    assert "!" not in _idf_safe("a!b")
    assert _idf_safe("Skyline One (dry run)") == "Skyline One (dry run)"  # unchanged
    assert _idf_safe(",,,") == "Building"  # never empty


# -- Fix 2: a simulation failure must not discard the report ----------------
def test_simulation_failure_keeps_checks_and_report(tmp_path, monkeypatch):
    import engine.pipeline as pl
    from engine.report.full_report import render_full

    monkeypatch.setattr(pl, "build_idf", lambda *a, **k: tmp_path / "x.idf")
    monkeypatch.setattr(pl, "build_idf_multizone", lambda *a, **k: tmp_path / "x.idf")

    def boom(*a, **k):
        raise RuntimeError("EnergyPlus boom")
    monkeypatch.setattr(pl, "run_simulation", boom)

    bj = tmp_path / "b.json"
    bj.write_text(json.dumps(DATA))
    res = pl.run_pipeline(bj, workdir=tmp_path, simulate=True)

    # simulation failed loudly...
    assert "Simulation FAILED" in res.simulation_note
    assert ("simulate", "failed") in [(s.name, s.status) for s in res.stages]
    # ...but the compliance checks and the report survived
    assert sum(len(v) for v in res.checks.values()) >= 10
    report = render_full(res)
    assert "ENTROPY" in report and "Simulation FAILED" in report
