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
    raise ValueError(_unsupported_message(suffix))


# Actionable, format-specific guidance. Grounded in what real files yield:
# a Revit .rvt is a closed binary (no offline parser), and a CAD-exported PDF
# is frequently a rendered raster with zero extractable geometry - so we refuse
# rather than OCR-guess dimensions from pixels (see docs/decisions/).
def _unsupported_message(suffix: str) -> str:
    guidance = {
        ".rvt": "Revit's native format cannot be parsed offline. In Revit: "
                "File > Export > IFC (IFC 2x3 or IFC4), then run Entropy on the "
                ".ifc - which goes end to end (checks + 3D view).",
        ".rfa": "Revit family files carry no building. Export the project as IFC.",
        ".dwg": "DWG is a closed Autodesk binary. Export DXF from your CAD tool "
                "(planned via ezdxf) or export IFC. See docs/decisions/dwg-pdf-ingestion.md.",
        ".pdf": "PDF drawings are frequently rendered images with NO extractable "
                "geometry or dimensions (confirmed on real CAD exports). Entropy "
                "will not guess dimensions from pixels. Supply IFC/DXF, or enter "
                "values through the gap file with sources.",
    }
    tip = guidance.get(suffix, "v0 accepts .json and .ifc.")
    return f"Unsupported input '{suffix}'. {tip}"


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
