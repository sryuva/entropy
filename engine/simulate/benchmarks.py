"""EPI sanity bands per building typology.

Bands are derived from (a) BEE/ECBC literature ranges for business-as-usual
Indian buildings and (b) our own measured runs of US DOE reference models
with real ISHRAE Delhi weather (docs/evidence/). They are SANITY bands -
"a result outside this range is suspicious" - not compliance thresholds.

Measured anchors (2026-07-19/20, EnergyPlus 26.1.0, New Delhi ISHRAE 2014):
- office:            DOE MediumOffice New2004      -> 166.3 kWh/m2.yr
- standalone_retail: DOE Stand-aloneRetail New2004 -> 183.4 kWh/m2.yr
"""
from __future__ import annotations

TYPOLOGY_BANDS: dict[str, tuple[float, float]] = {
    # typology: (low, high) kWh/m2.yr - plausible range incl. efficient designs
    "office": (60.0, 220.0),
    "standalone_retail": (80.0, 280.0),
}


def sanity_check(epi: float, typology: str) -> dict:
    """Return a verdict on whether an EPI is plausible for the typology.

    Unknown typologies return status 'no_band' - never a silent pass.
    """
    band = TYPOLOGY_BANDS.get(typology)
    if band is None:
        return {"status": "no_band", "typology": typology,
                "note": f"No sanity band recorded for '{typology}'. "
                        f"Known: {sorted(TYPOLOGY_BANDS)}. Result unreviewed."}
    lo, hi = band
    ok = lo <= epi <= hi
    return {"status": "in_band" if ok else "OUT_OF_BAND",
            "typology": typology, "epi": epi, "band": band,
            "note": "" if ok else
            f"EPI {epi} outside plausible {typology} range {band} - "
            "inspect the model before trusting this number."}
