"""EnergyPlus simulation lane (Sprint 1).

Interface is fixed now so the checker/report don't change when simulation
lands. Implementation will use eppy (IDF manipulation) and honeybee-energy /
genEPJ patterns for model generation. Whole-building performance method
(ECBC 2017 Chapter 3 compliance path 2) consumes these results; the
prescriptive checker in engine/check does not need them.
"""
from __future__ import annotations


class SimulationNotAvailable(RuntimeError):
    pass


def run_simulation(idf_path: str, weather_epw: str) -> dict:
    """Run EnergyPlus and return {'epi_kwh_m2_yr': float, ...}.

    Requires the `simulate` extra (eppy) and a local EnergyPlus install.
    """
    raise SimulationNotAvailable(
        "Simulation lane lands in Sprint 1. Prescriptive checks (Chapter 4/6) "
        "do not require it."
    )
