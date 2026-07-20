"""Building ingestion: IFC via IfcOpenShell when available, JSON always.

The JSON path is the v0 contract (examples/sample_building.json). The IFC
path extracts what it can and reports what it could not - missing values
surface as NEEDS_DATA downstream, never guessed.
"""
from __future__ import annotations

import json
from pathlib import Path

from engine.models import Building


def load_building(path: Path) -> Building:
    suffix = path.suffix.lower()
    if suffix == ".json":
        return Building(**json.loads(path.read_text()))
    if suffix == ".ifc":
        return _load_ifc(path)
    raise ValueError(
        f"Unsupported input '{suffix}'. v0 accepts .json and .ifc; "
        "DWG/PDF extraction lands in Sprint 1."
    )


def _load_ifc(path: Path) -> Building:
    try:
        import ifcopenshell
    except ImportError as exc:
        raise RuntimeError(
            "ifcopenshell not installed. Run: pip install -e '.[ingest]'"
        ) from exc
    model = ifcopenshell.open(str(path))
    project = model.by_type("IfcProject")
    name = project[0].Name if project and project[0].Name else path.stem
    site = model.by_type("IfcSite")
    city = ""
    if site and getattr(site[0], "SiteAddress", None):
        towns = getattr(site[0].SiteAddress, "Town", None)
        city = towns or ""
    # Envelope parameters are NOT derivable reliably from typical IFC exports
    # without material libraries - leave them None so checks show NEEDS_DATA.
    # City is NOT defaulted: an unknown location must be supplied by a human
    # (it selects the climate zone), never guessed.
    return Building(name=name, city=city or "")
