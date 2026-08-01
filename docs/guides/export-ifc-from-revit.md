# Export IFC from Revit for Entropy

A one-page guide for architects/BIM leads sending a model to Entropy. Goal: an
IFC that carries **geometry + spaces + MEP element types** so Entropy's checks
and 3D view work. (Thermal values like U-factors are NOT in any IFC — Entropy
asks for those separately via the gap file, with sources.)

## Why IFC (not .rvt or a PDF)

- `.rvt` is Revit's closed format — no tool can read the model outside Revit.
- A drawing PDF is usually a rendered picture — no extractable geometry.
- **IFC is the open, standard export every BIM tool speaks.** It's one export.

## Steps (Revit)

1. **File → Export → IFC.**
2. Click **Modify setup** and set:
   - **IFC version:** `IFC 2x3 Coordination View 2.0` (most compatible) or
     `IFC 4 Reference View`. Either works.
   - **Space boundaries:** `1st level` (so rooms export as `IfcSpace`).
   - **Property sets:** tick **Export Revit property sets** and
     **Export IFC common property sets**.
   - **Export base quantities:** ON (areas/volumes ride along).
   - **Split walls, columns, ducts by level:** ON.
   - **Phase to export:** the constructed/new phase.
3. **Category mapping — make sure MEP is included.** In the export categories,
   confirm these are exported (not "Not Exported"):
   - Mechanical / HVAC: Ducts, Duct Fittings, Air Terminals, Mechanical Equipment
   - Plumbing: Pipes, Pipe Fittings, Plumbing Fixtures, Sprinklers (fire)
   - Electrical: Cable Trays, Conduits, Electrical Fixtures/Equipment, Lighting
   - Architecture: Walls, Floors, Roofs, Windows, Doors, Columns
   - **Rooms → export as IfcSpace** (needed for areas + the 3D "Spaces" layer)
4. **Export.** Send Entropy the resulting `.ifc` file.

## Quick quality check (before sending)

- File is `.ifc` and opens in a free viewer (e.g. usBIM.viewer, BIMcollab ZOOM).
- You can see walls AND the MEP runs (ducts/pipes/cables) in 3D.
- Rooms show up as spaces.

Entropy will confirm what it read: `entropy view your.ifc` renders the model
colour-coded by discipline (architecture / mechanical / plumbing / fire /
electrical) — if the MEP is missing there, the export dropped it; redo step 3.

## What Entropy still needs from you (not in the IFC)

The IFC gives geometry. It does **not** carry thermal/systems values, so after
ingest Entropy produces a short gap list to fill **with sources**:
- Envelope U-factors (roof / wall / fenestration), SHGC — from the construction
  spec / glazing datasheet
- Lighting power density — from the lighting schedule
- HVAC COP, fan power, etc. — from equipment schedules
- Project **city** (sets the ECBC climate zone) and **building type**

Fill each with the document it came from; Entropy rejects a value with no
source. Everything unfilled is reported as NEEDS_DATA, never guessed.

## Common mistakes
- **Exporting a view instead of the model** → geometry missing. Export the
  project/3D model, not a sheet.
- **MEP categories set to "Not Exported"** → the 3D view shows no pipes/ducts.
- **Space boundaries "None"** → no IfcSpace, no room areas.
- **Sending the `.rvt`** → we can't read it; export IFC.
