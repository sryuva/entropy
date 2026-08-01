# Decision: DWG / PDF ingestion approach (Milestone 4, P2)

Status: **recommendation — no parsing code written yet** (per milestone non-goal).
Date: 2026-07-22.

We promise IFC / DWG / PDF. IFC is live (IfcOpenShell). This note decides how to
approach the other two before writing any code, because the naive reading of
"support DWG and PDF" hides two very different difficulty cliffs.

## TL;DR recommendation

1. **Do NOT parse native DWG. Standardise on DXF via `ezdxf`.** Ask for a DXF
   export (every CAD tool that writes DWG also exports DXF). Treat "DWG support"
   in the product as "DWG-family CAD, submitted as DXF."
2. **For PDF, only commit to structured/vector PDFs** (via `pymupdf`), and only
   as an *assist* to a human, not an authority. **Refuse scanned PDFs** at
   ingest with a clear message rather than OCR-guessing dimensions.
3. **Build order: DXF first, structured-PDF second, scanned-PDF never (as an
   automated dimension source).** DXF has real geometry; a vector PDF has
   geometry but weak semantics; a scanned PDF has pixels.

This keeps the honesty rule intact: none of these formats reliably yield the
envelope U-factors / SHGC / areas we need, so every path must produce
`NEEDS_DATA` for anything it cannot read exactly — the same contract IFC
ingestion already follows.

> **Watch-item (2026-08-01):** an LLM-via-MCP "read blueprint photos → 3D model"
> workflow (Kimi K3 + Blender MCP) is circulating as a possible
> blueprint-to-model front-end. It is a *potential* future ingestion path, but
> its engineering accuracy is **unproven** (Blender is mesh/viz, not BIM) and the
> viral case study has no verifiable source. **Do not build on it yet.** Full
> analysis: `docs/intel/kimi-k3-blender-mcp-mep-2026-08-01.md`.

## Empirical check (2026-08-01): a real Revit PDF + RVT

Tested two real files (a Q-CAD Revit 2015 office sample: `arch5_revit.pdf` +
`.rvt`). Findings that confirm this decision:

- The **PDF**, though PostScript-generated from Revit (not a phone scan), had
  **0 text characters, no fonts, no meaningful vector paths - just 42 raster
  image tiles** on a 36x24" sheet. It is a rendered *picture* of a 3D view, not
  a dimensioned drawing. There was nothing to extract. This is precisely why we
  refuse to treat PDFs as an automated dimension source: "vector PDF" is not a
  safe assumption even from CAD.
- The **RVT** is an OLE2 compound binary. We can read `BasicFileInfo` (Revit
  version) and a tiny embedded preview thumbnail, but **not the model geometry**
  - there is no open offline RVT parser. The correct path is IFC export from
  Revit (one click), which Entropy then ingests end to end.

Loader now refuses `.rvt/.rfa/.dwg/.pdf` with format-specific, actionable
guidance instead of a generic error.

## DWG

- DWG is a **proprietary, closed Autodesk binary** format that changes with each
  AutoCAD release. There is no robust open-source native DWG reader.
  - **ODA (Open Design Alliance) SDK** reads DWG well but is a **commercial,
    licensed** C++ SDK — a cost + integration burden we should not take on pre-
    revenue.
  - **LibreDWG** (GPL) exists but is incomplete, version-sensitive, and GPL
    (licensing friction for a commercial product).
- **DXF** (Drawing Exchange Format) is the documented interchange format for the
  same CAD data. **`ezdxf`** (Python, MIT, actively maintained) parses DXF
  reliably: layers, entities (LINE, LWPOLYLINE, CIRCLE, TEXT, DIMENSION,
  INSERT/blocks), units, and model space.
- **What we can actually extract from DXF**: geometry (wall lines, room
  polylines → areas and perimeters), layer names, text/dimension annotations,
  drawing units. **What we cannot**: material assemblies, U-factors, SHGC,
  system data — none of that lives in a 2D CAD drawing. So DXF gets us
  *geometry + gaps*, exactly like IFC, and everything thermal stays `NEEDS_DATA`.
- **Accuracy tradeoff**: geometry is exact *if* the drawing is clean and we know
  the layer convention. Real-world drawings have inconsistent layering, so
  area/WWR extraction will need per-project layer mapping (a human confirms
  "walls are on layer A-WALL"). Plan for a layer-mapping step, not auto-magic.

## PDF

Two populations, very different:

- **Structured / vector architectural PDFs** (exported from CAD/BIM): contain
  real vector paths and selectable text. **`pymupdf` (fitz)** or `pdfplumber`
  can extract text, dimension labels, and vector lines. Useful as an *assist*:
  pull the title-block metadata, scale, and dimension callouts to pre-fill a gap
  file for human confirmation. **Not** a reliable source of closed-polygon areas
  (vector paths in a PDF rarely carry room topology).
- **Scanned / raster PDFs** (a photo/scan of a paper drawing): just pixels.
  Extracting dimensions needs **OCR (Tesseract)** + line detection (OpenCV), and
  the accuracy on hand-annotated construction drawings is **low and
  unverifiable** — precisely the "plausible-looking number" trap the project
  rule forbids. We should **detect and refuse** these at ingest ("scanned PDF
  detected; please supply DXF or a vector PDF"), not guess.

- **How to tell them apart**: a structured PDF has an extractable text layer and
  vector drawings (`page.get_text()` non-empty, `page.get_drawings()` populated);
  a scanned PDF is one big image per page with no text. This detection is cheap
  and should gate ingestion.

## Proposed (future) implementation shape — for reference, not this milestone

```
engine/ingest/dxf.py     ezdxf -> geometry (areas, perimeter, WWR candidates)
                         + layer-mapping step; thermal props -> NEEDS_DATA
engine/ingest/pdf.py     pymupdf: classify vector vs scanned;
                         vector -> metadata/dimension assist -> gap file;
                         scanned -> refuse with a clear message
```

Both feed the same `Building` model + `entropy gaps` flow that IFC uses, so
nothing downstream changes. Dependencies would be new optional extras
(`.[ingest-cad]` = ezdxf, `.[ingest-pdf]` = pymupdf), mirroring the existing
`.[ingest]` (IfcOpenShell) split.

## Why this is the honest choice

Every one of these formats is a *geometry* source at best; none carries the
thermal/systems values a compliance check needs. Pretending "PDF upload" means
"automated compliance from a scan" would manufacture confidence we don't have.
DXF-first + vector-PDF-assist + refuse-scans keeps ingestion truthful: it
extracts what is really there and surfaces everything else as `NEEDS_DATA`.
