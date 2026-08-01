"""NEEDS_DATA resolution flow.

Gaps in ingestion never dead-end: `gaps()` writes a structured gap file
listing every missing parameter; a human fills `value` and `source` for
each; `apply_resolutions()` merges them back into the Building. A
resolution without a source is rejected - provenance is part of the value.

Flow:
  entropy gaps building.json          -> building.gaps.json (template)
  <human edits building.gaps.json: fills value + source per gap>
  entropy run building.json --resolutions building.gaps.json
"""
from __future__ import annotations

import json
from pathlib import Path

from engine.models import Building, BuildingEnvelope

# parameters the pipeline can consume, with human-facing prompts
KNOWN_PARAMETERS = {
    "roof_u_w_m2k": "Roof assembly U-factor, W/m2.K (from construction spec)",
    "wall_u_w_m2k": "External wall assembly U-factor, W/m2.K",
    "fenestration_u_w_m2k": "Window assembly U-factor, W/m2.K (from glazing datasheet)",
    "fenestration_shgc": "Window SHGC (from glazing datasheet)",
    "wwr_percent": "Window-to-wall ratio, percent (from elevations)",
    "srr_percent": "Skylight-to-roof ratio, percent (0 if no skylights)",
    "lpd_w_m2": "Interior lighting power density, W/m2 (from lighting schedule)",
    "unitary_ac_cop": "Unitary AC COP, W/W (from equipment datasheet)",
    "chiller_cop": "Chiller COP, W/W (from equipment datasheet)",
    "hvac_oversize_percent": "HVAC oversizing vs calculated load, percent",
    "fan_w_per_cmh": "Fan power per unit airflow, W per m3/h",
    "economizer_provided": "Air-side economizer provided? 1 yes / 0 no",
}

ENVELOPE_FIELDS = set(BuildingEnvelope.model_fields)


# Identity fields that an IFC export usually does NOT carry but the checks
# require. They are resolved the same way as parameters (value + source), so an
# IFC can be taken all the way through the pipeline without hand-editing JSON.
IDENTITY_FIELDS = {
    "city": "Project city / location - selects the ECBC climate zone "
            "(from the site plan / project brief)",
    "building_type": "Building type slug per schema/ecbc/lighting.json "
                     "(e.g. office, hotel, hospital) - drives the lighting check",
}


def gaps(building: Building) -> list[dict]:
    """List every consumable parameter the building is missing."""
    out = []
    # Identity gaps first: without a location the climate zone is unknown, and
    # the pipeline (correctly) refuses to guess it.
    if not (building.city or "").strip():
        out.append({"parameter": "city", "prompt": IDENTITY_FIELDS["city"],
                    "value": None, "source": ""})
    if not building.building_type:
        out.append({"parameter": "building_type",
                    "prompt": IDENTITY_FIELDS["building_type"],
                    "value": None, "source": ""})
    extras = building.extras or {}
    for param, prompt in KNOWN_PARAMETERS.items():
        if param in ENVELOPE_FIELDS:
            have = getattr(building.envelope, param) is not None
        else:
            have = extras.get(param) is not None
        if not have:
            out.append({"parameter": param, "prompt": prompt,
                        "value": None, "source": ""})
    return out


def write_gap_file(building: Building, path: Path) -> int:
    g = gaps(building)
    path.write_text(json.dumps({
        "project": building.name,
        "instructions": "Fill 'value' AND 'source' for each gap you can "
                        "resolve. Source = the document the value came from "
                        "(drawing no., datasheet, schedule). Entries without "
                        "a source are rejected. Leave value null if unknown - "
                        "it stays NEEDS_DATA in the report.",
        "resolutions": g,
    }, indent=2))
    return len(g)


def apply_resolutions(building: Building, path: Path) -> tuple[Building, list[str]]:
    """Merge a filled gap file into the building. Returns (building, notes)."""
    raw = json.loads(path.read_text())
    notes: list[str] = []
    extras = dict(building.extras or {})
    for res in raw.get("resolutions", []):
        param, value = res.get("parameter"), res.get("value")
        source = (res.get("source") or "").strip()
        if value is None:
            continue
        if param not in KNOWN_PARAMETERS and param not in IDENTITY_FIELDS:
            raise ValueError(f"Unknown parameter in resolutions: '{param}'")
        if not source:
            raise ValueError(
                f"Resolution for '{param}' has a value but no source. "
                "Provenance is required - name the drawing/datasheet."
            )
        if param in IDENTITY_FIELDS:
            setattr(building, param, value)
        elif param in ENVELOPE_FIELDS:
            setattr(building.envelope, param, value)
        else:
            extras[param] = value
        notes.append(f"{param} = {value} (source: {source})")
    building.extras = extras or None
    return building, notes
