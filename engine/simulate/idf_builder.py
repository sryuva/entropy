"""Build an EnergyPlus input (IDF) from a Building model via eppy.

Produces a deliberately simple single-zone box model in v0: enough to get a
whole-building EPI number flowing through the pipeline. Geometry fidelity
improves when IFC ingestion (engine/ingest) lands real surfaces.

Requires the `simulate` extra (eppy) and an EnergyPlus install for the IDD.
"""
from __future__ import annotations

from pathlib import Path

from engine.models import Building
from engine.simulate.runner import find_energyplus, SimulationNotAvailable

# ECBC-relevant weather files, keyed by climate zone. Populated by ops with
# ISHRAE .epw files; paths resolved relative to ENTROPY_WEATHER_DIR.
ZONE_EPW = {
    "hot_dry": "Ahmedabad.epw",
    "warm_humid": "Chennai.epw",
    "composite": "NewDelhi.epw",
    "temperate": "Bengaluru.epw",
    "cold": "Shimla.epw",
}


def build_idf(building: Building, out_dir: Path,
              floor_area_m2: float = 1000.0, floors: int = 1) -> Path:
    try:
        from eppy.modeleditor import IDF
    except ImportError as exc:
        raise SimulationNotAvailable(
            "eppy not installed. Run: pip install -e '.[simulate]'"
        ) from exc

    eplus = find_energyplus()
    IDF.setiddname(str(eplus.idd))

    idf = IDF()
    idf.new()
    idf.newidfobject("BUILDING", Name=building.name,
                     Terrain="City", Solar_Distribution="FullExterior")
    idf.newidfobject("SIMULATIONCONTROL",
                     Do_Zone_Sizing_Calculation="Yes",
                     Do_System_Sizing_Calculation="Yes",
                     Run_Simulation_for_Weather_File_Run_Periods="Yes")
    idf.newidfobject("RUNPERIOD", Name="annual",
                     Begin_Month=1, Begin_Day_of_Month=1,
                     End_Month=12, End_Day_of_Month=31)
    idf.newidfobject("TIMESTEP", Number_of_Timesteps_per_Hour=4)
    # v0 zone: floor-area box, envelope parameters injected as simple
    # constructions once material mapping lands (Sprint 1 follow-up).
    idf.newidfobject("ZONE", Name="Z1")
    idf.newidfobject("OUTPUT:METER", Key_Name="Electricity:Facility",
                     Reporting_Frequency="RunPeriod")
    idf.newidfobject("OUTPUT:METER", Key_Name="NaturalGas:Facility",
                     Reporting_Frequency="RunPeriod")

    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{building.name.lower().replace(' ', '-')}.idf"
    idf.saveas(str(path))
    return path
