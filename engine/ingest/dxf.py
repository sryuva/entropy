"""DXF / DWG ingestion.

DXF is the honest CAD path: ezdxf reads real geometry, layers, text, and units.
DWG (a closed Autodesk binary) is converted to DXF first via a locally installed
ODA File Converter - free, and empirically the reliable converter (7/7 clean on a
real project set where LibreDWG managed 1/7). See docs/decisions/dwg-pdf-ingestion.md.

Neither format carries thermal or systems values, so this loader behaves exactly
like the IFC path: it extracts the project identity and a truthful *layer
inventory*, and leaves every envelope and systems parameter None so the checks
report NEEDS_DATA. It deliberately does NOT compute an area or a window-to-wall
ratio to feed a verdict - a real WWR needs a human-confirmed layer map (which
layer is the exterior wall, which is glazing, which floor, interior vs exterior
glass). Guessing that from layer names would manufacture a number, which the
project forbids. The inventory exists to help the human do the gap-fill, never to
stand in for it.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from engine.models import Building

# ezdxf $INSUNITS code -> human name. Surfaced in the inventory; a wrong-units
# drawing is a common, silent source of 1000x geometry errors, so we show it.
_UNIT_NAMES = {
    0: "unitless", 1: "in", 2: "ft", 4: "mm", 5: "cm", 6: "m",
    8: "microinch", 9: "mil", 14: "dm", 21: "us-survey-ft",
}

# Layer-name fragments that usually hold envelope geometry (AIA / ISO 13567
# style layering). Used ONLY to annotate the inventory for the human doing the
# gap-fill - never to auto-derive a compliance value.
_ENVELOPE_HINTS = {
    "wall": r"WALL|-WAL\b|MUR",
    "glazing": r"GLAZ|WIND|-WIN\b|-GLZ",
    "door": r"DOOR|-DOR\b|-DR\b",
    "column": r"COLU|-COL\b",
    "roof": r"ROOF|-RF\b",
    "space/room": r"ROOM|SPACE|-SPC\b|AREA",
}

# Where the free ODA File Converter installs on macOS. Override with
# ENTROPY_ODA_CONVERTER for other platforms / custom locations.
_ODA_MAC = "/Applications/ODAFileConverter.app/Contents/MacOS/ODAFileConverter"


def _require_ezdxf():
    try:
        import ezdxf  # noqa: F401
        return ezdxf
    except ImportError as exc:  # pragma: no cover - env-dependent
        raise RuntimeError(
            "ezdxf not installed. Run: pip install -e '.[ingest-cad]'"
        ) from exc


def find_oda_converter() -> str | None:
    """Locate the ODA File Converter binary, or None if not installed."""
    env = os.environ.get("ENTROPY_ODA_CONVERTER")
    if env and Path(env).exists():
        return env
    if Path(_ODA_MAC).exists():
        return _ODA_MAC
    return shutil.which("ODAFileConverter")


def dwg_to_dxf(dwg_path: Path, out_dir: Path) -> Path:
    """Convert one DWG to DXF via ODA File Converter. Returns the DXF path.

    ODA works folder-to-folder, so we stage the single file in a temp input
    directory and read the one DXF back. Raises a clear, actionable error if the
    converter is missing or produced nothing.
    """
    oda = find_oda_converter()
    if not oda:
        raise RuntimeError(
            f"DWG input needs the ODA File Converter (free). Not found at "
            f"{_ODA_MAC} or on PATH. Install it from opendesign.com/guestfiles, "
            f"or set ENTROPY_ODA_CONVERTER, or export DXF/IFC from the CAD tool."
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as staged:
        staged_dwg = Path(staged) / dwg_path.name
        shutil.copy2(dwg_path, staged_dwg)
        # args: inFolder outFolder outVersion outType recurse audit [filter]
        subprocess.run(
            [oda, staged, str(out_dir), "ACAD2018", "DXF", "0", "1", "*.dwg"],
            check=False, capture_output=True, text=True,
        )
    produced = out_dir / (dwg_path.stem + ".dxf")
    if not produced.exists() or produced.stat().st_size < 512:
        raise RuntimeError(
            f"ODA File Converter did not produce a usable DXF for "
            f"'{dwg_path.name}'. The DWG may be corrupt or password-protected; "
            f"try exporting DXF/IFC directly from the CAD tool."
        )
    return produced


def _read_dxf_doc(dxf_path: Path):
    """Read a DXF, falling back to ezdxf recover mode for imperfect files."""
    ezdxf = _require_ezdxf()
    try:
        return ezdxf.readfile(str(dxf_path))
    except ezdxf.DXFStructureError:
        from ezdxf import recover
        doc, _auditor = recover.readfile(str(dxf_path))
        return doc


def dxf_inventory(doc) -> dict:
    """A truthful summary of what the drawing contains, for the human gap-fill.

    Never fed into a check. Reports units, layer/entity counts, the busiest
    layers, and which layers match envelope hints - the information a person
    needs to confirm a layer map before any geometry is trusted.
    """
    msp = doc.modelspace()
    per_layer: dict[str, int] = {}
    total = 0
    for e in msp:
        total += 1
        lyr = getattr(e.dxf, "layer", "0")
        per_layer[lyr] = per_layer.get(lyr, 0) + 1

    matched: dict[str, list[str]] = {}
    for group, pattern in _ENVELOPE_HINTS.items():
        hits = sorted(l for l in per_layer if re.search(pattern, l, re.I))
        if hits:
            matched[group] = hits

    top = sorted(per_layer.items(), key=lambda kv: kv[1], reverse=True)[:8]
    return {
        "units": _UNIT_NAMES.get(int(getattr(doc, "units", 0) or 0), "unknown"),
        "layer_count": len(list(doc.layers)),
        "entity_count": total,
        "top_layers": top,
        "envelope_layers": matched,
    }


def load_dxf(path: Path, *, log=print) -> Building:
    """Load a .dxf (or .dwg via ODA) into a Building.

    Identity and every envelope/systems value are left for the gap-fill (city
    selects the climate zone and is never guessed; U-factors etc. are not in a
    CAD drawing at all). A concise, honest inventory is logged so the human can
    map layers before trusting any geometry.
    """
    suffix = path.suffix.lower()
    if suffix == ".dwg":
        with tempfile.TemporaryDirectory() as out:
            dxf_path = dwg_to_dxf(path, Path(out))
            doc = _read_dxf_doc(dxf_path)
            inv = dxf_inventory(doc)
    elif suffix == ".dxf":
        doc = _read_dxf_doc(path)
        inv = dxf_inventory(doc)
    else:  # pragma: no cover - dispatch guards this
        raise ValueError(f"load_dxf expects .dxf or .dwg, got '{suffix}'")

    _log_inventory(path, inv, log)
    # Name from the file; city empty -> NEEDS_DATA (never a silent default).
    return Building(name=path.stem, city="")


def _log_inventory(path: Path, inv: dict, log) -> None:
    log(f"[dxf] {path.name}: {inv['entity_count']} entities, "
        f"{inv['layer_count']} layers, units={inv['units']}")
    if inv["envelope_layers"]:
        parts = ", ".join(f"{g} ({len(ls)})" for g, ls in inv["envelope_layers"].items())
        log(f"[dxf] envelope layers present: {parts}")
        log("[dxf] geometry is NOT auto-measured: confirm the layer map, then "
            "supply WWR/areas via the gap file with a source.")
    else:
        log("[dxf] no standard envelope layers detected - all envelope values "
            "will be NEEDS_DATA until supplied via the gap file.")
