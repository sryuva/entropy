"""Full pipeline orchestrator: ingest -> check -> simulate -> cost -> report.

Each stage records an honest status. Nothing is faked: a stage that cannot
run reports WHY (missing tool, missing data) and the report prints it.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from engine.check.envelope import check_envelope
from engine.check.generic import check_chapter
from engine.check.lighting import check_lighting
from engine.ingest.loader import load_building
from engine.ingest.resolve import apply_resolutions
from engine.models import Building, ClauseCheck
from engine.review.workflow import ReviewRecord
from engine.simulate.benchmarks import sanity_check
from engine.simulate.idf_builder import build_idf, build_idf_multizone
from engine.simulate.runner import (SimulationNotAvailable, epw_for_zone,
                                    run_simulation, resolve_zone_of)
from costdb.estimate import CostEstimate, estimate


@dataclass
class StageResult:
    name: str
    status: str           # ok | skipped | failed
    detail: str = ""


@dataclass
class PipelineResult:
    building: Building
    stages: list[StageResult] = field(default_factory=list)
    checks: dict[str, list[ClauseCheck]] = field(default_factory=dict)
    simulation: dict | None = None
    simulation_note: str = ""
    cost: CostEstimate | None = None
    cost_note: str = ""
    resolution_notes: list[str] = field(default_factory=list)
    review: ReviewRecord | None = None


def run_pipeline(building_file: Path, *, resolutions: Path | None = None,
                 boq: Path | None = None, costdb_file: Path | None = None,
                 state: str | None = None, floor_area_m2: float = 1000.0,
                 workdir: Path = Path("out"), simulate: bool = True,
                 multizone: bool = False, typology: str = "office",
                 review_file: Path | None = None,
                 progress=lambda msg: None) -> PipelineResult:
    # -- stage 1: upload/ingest -------------------------------------------
    progress("[1/4] Upload: reading building file")
    building = load_building(building_file)
    result = PipelineResult(building=building)
    if resolutions and resolutions.exists():
        building, notes = apply_resolutions(building, resolutions)
        result.resolution_notes = notes
        progress(f"      applied {len(notes)} human resolution(s)")
    result.stages.append(StageResult("upload", "ok", building_file.name))

    # -- stage 2: checks + simulation -------------------------------------
    progress("[2/4] Simulate: clause checks")
    result.checks["envelope"] = check_envelope(building)
    result.checks["lighting"] = check_lighting(building)
    result.checks["hvac"] = check_chapter(building, "hvac.json", state=state)
    result.checks["electrical"] = check_chapter(building, "electrical.json", state=state)
    result.checks["renewable"] = check_chapter(building, "renewable.json", state=state)

    if simulate:
        try:
            sim_dir = workdir / "sim"
            builder = build_idf_multizone if multizone else build_idf
            idf = builder(building, sim_dir, floor_area_m2=floor_area_m2)
            zone = building.zone or resolve_zone_of(building)
            progress(f"      EnergyPlus annual run, zone {zone}")
            result.simulation = run_simulation(
                idf, epw_for_zone(zone), sim_dir / "run", floor_area_m2)
            result.simulation["model"] = "multizone" if multizone else "single-zone"
            result.simulation["sanity"] = sanity_check(
                result.simulation["epi_kwh_m2_yr"], typology)
            result.stages.append(StageResult("simulate", "ok",
                f"EPI {result.simulation['epi_kwh_m2_yr']} kWh/m2.yr "
                f"({result.simulation['model']}, "
                f"sanity {result.simulation['sanity']['status']})"))
        except (SimulationNotAvailable, ValueError) as exc:
            result.simulation_note = str(exc)
            result.stages.append(StageResult("simulate", "skipped", str(exc)))
            progress(f"      simulation skipped: {exc}")
        except Exception as exc:  # noqa: BLE001 - sim failure must not lose the report
            # A simulation runtime failure (e.g. EnergyPlus error) must fail
            # LOUDLY but must not discard the compliance checks, which are
            # computed independently. Surface it; keep the deliverable.
            result.simulation_note = f"Simulation FAILED: {exc}"
            result.stages.append(StageResult("simulate", "failed", str(exc)))
            progress(f"      simulation FAILED (checks unaffected): {exc}")
    else:
        result.simulation_note = "Simulation disabled for this run."
        result.stages.append(StageResult("simulate", "skipped", "disabled"))

    # -- stage 3: cost ------------------------------------------------------
    if boq and costdb_file:
        progress("[3/4] Cost: pricing bill of quantities")
        result.cost = estimate(boq, costdb_file)
        note = (f"{result.cost.deliverable_lines} priced, "
                f"{result.cost.withheld_lines} withheld (awaiting quoted data)")
        result.cost_note = note
        result.stages.append(StageResult("cost", "ok", note))
    else:
        result.cost_note = "No BOQ supplied; cost section omitted."
        result.stages.append(StageResult("cost", "skipped", "no BOQ"))

    # -- stage 4: review state ---------------------------------------------
    progress("[4/4] Sign-off: review state")
    if review_file and review_file.exists():
        result.review = ReviewRecord.load(review_file)
        result.stages.append(StageResult("review", "ok", result.review.state.value))
    else:
        result.review = ReviewRecord(project=building.name)
        result.stages.append(StageResult("review", "ok",
                                         "DRAFT (no review record supplied)"))
    return result
