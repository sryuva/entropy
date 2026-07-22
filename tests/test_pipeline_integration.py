"""Integration test: full pipeline on the fixture building.

Simulation runs for real when EnergyPlus is installed; otherwise that stage
must report itself skipped with a reason (never a fake EPI).
"""
from pathlib import Path

import pytest

from engine.pipeline import run_pipeline
from engine.report.full_report import render_full
from engine.simulate.runner import SimulationNotAvailable, find_energyplus

FIXTURE = Path(__file__).resolve().parent.parent / "examples" / "skyline_one.json"
BOQ = FIXTURE.parent / "skyline_one.boq.json"
SEED = FIXTURE.parent.parent / "costdb" / "seed" / "seed.jsonl"


def _has_eplus() -> bool:
    try:
        find_energyplus()
        return True
    except SimulationNotAvailable:
        return False


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    wd = tmp_path_factory.mktemp("pipe")
    if not SEED.exists():
        import subprocess, sys
        subprocess.run([sys.executable, "costdb/generate_seed.py",
                        "--count", "5000"], check=True,
                       cwd=FIXTURE.parent.parent)
    return run_pipeline(FIXTURE, boq=BOQ, costdb_file=SEED,
                        floor_area_m2=1000.0, workdir=wd,
                        simulate=_has_eplus())


def test_all_stages_report(result):
    names = [s.name for s in result.stages]
    assert names == ["upload", "simulate", "cost", "review"]
    assert all(s.status in ("ok", "skipped") for s in result.stages)


def test_checks_cover_all_chapters(result):
    assert set(result.checks) == {"envelope", "lighting", "hvac",
                                  "electrical", "renewable"}
    assert sum(len(v) for v in result.checks.values()) >= 10


def test_known_deviation_is_caught(result):
    lighting = {c.clause_id: c for c in result.checks["lighting"]}
    lpd = next(iter(lighting.values()))
    assert lpd.verdict.value == "FAIL"          # 9.84 > 9.5 office limit


def test_simulated_prices_all_withheld(result):
    assert result.cost is not None
    assert result.cost.withheld_lines == len(result.cost.lines)
    assert result.cost.total_inr == 0.0


@pytest.mark.skipif(not _has_eplus(), reason="EnergyPlus not installed")
def test_simulation_produced_real_epi(result):
    assert result.simulation is not None
    epi = result.simulation["epi_kwh_m2_yr"]
    assert result.simulation["hours"] == 8760
    assert 40 < epi < 400, f"EPI {epi} outside plausible building range"


def test_report_is_honest(result):
    report = render_full(result)
    assert "DRAFT - NOT FOR SUBMISSION" in report
    assert "WITHHELD" in report
    assert "PENDING" in report                   # stamp
    assert "ECBC 2017 4.3.1" in report           # clause citations
