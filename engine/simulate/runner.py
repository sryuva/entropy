"""EnergyPlus execution + result parsing.

The pipeline degrades honestly: if EnergyPlus is not installed the caller
gets SimulationNotAvailable with the install hint, never a fake number.
"""
from __future__ import annotations

import csv
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


class SimulationNotAvailable(RuntimeError):
    pass


@dataclass
class EnergyPlusInstall:
    exe: Path
    idd: Path


def find_energyplus() -> EnergyPlusInstall:
    """Locate EnergyPlus from ENERGYPLUS_DIR or common install paths."""
    candidates = []
    if os.environ.get("ENERGYPLUS_DIR"):
        candidates.append(Path(os.environ["ENERGYPLUS_DIR"]))
    candidates += sorted(Path("/Applications").glob("EnergyPlus*"), reverse=True)
    candidates += sorted(Path("/usr/local").glob("EnergyPlus*"), reverse=True)
    for c in candidates:
        exe = c / "energyplus"
        idd = c / "Energy+.idd"
        if exe.exists() and idd.exists():
            return EnergyPlusInstall(exe=exe, idd=idd)
    if shutil.which("energyplus"):
        exe = Path(shutil.which("energyplus"))
        idd = exe.parent / "Energy+.idd"
        if idd.exists():
            return EnergyPlusInstall(exe=exe, idd=idd)
    raise SimulationNotAvailable(
        "EnergyPlus not found. Install from energyplus.net (free) and/or set "
        "ENERGYPLUS_DIR to the install directory."
    )


def run_simulation(idf_path: Path, weather_epw: Path, out_dir: Path,
                   floor_area_m2: float) -> dict:
    """Run EnergyPlus; return {'epi_kwh_m2_yr': float, 'raw': meter dict}."""
    eplus = find_energyplus()
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [str(eplus.exe), "-w", str(weather_epw), "-d", str(out_dir),
           "-r", str(idf_path)]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    if res.returncode != 0:
        raise RuntimeError(
            f"EnergyPlus failed (rc={res.returncode}). Tail of err:\n"
            + (res.stderr or res.stdout)[-2000:]
        )
    meters = parse_meter_csv(out_dir / "eplusmtr.csv")
    total_kwh = sum(meters.values()) / 3.6e6  # J -> kWh
    return {
        "epi_kwh_m2_yr": round(total_kwh / floor_area_m2, 1),
        "raw_meters_J": meters,
    }


def parse_meter_csv(path: Path) -> dict:
    if not path.exists():
        raise RuntimeError(f"Meter output not found at {path}")
    out: dict[str, float] = {}
    with open(path) as fh:
        reader = csv.reader(fh)
        header = next(reader)
        rows = list(reader)
        if not rows:
            return out
        last = rows[-1]
        for name, value in zip(header[1:], last[1:]):
            try:
                out[name.strip()] = float(value)
            except ValueError:
                continue
    return out
