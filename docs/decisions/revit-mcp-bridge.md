# Decision: should Entropy ship a Revit MCP plugin / bridge?

Date: 2026-08-01. Prompted by the r/bim "Claude Code to automate Revit/BIM"
thread + the `mcp-servers-for-revit/revit-mcp` repo (445 stars). Backed by a
`/last30days` sweep (see docs/intel/competitive-accc-2026-08-01.md).

## The question

A Revit MCP plugin (pyRevit + MCP + Claude Code) lets an AI read and drive a
live Revit model in natural language. Should Entropy build a Revit-side bridge
that pushes a firm's model straight into our compliance pipeline?

## TL;DR — **No full MCP plugin now. Phase it.**

1. **Now (0 code):** the manual path — architect does one-click IFC export and
   runs Entropy. Covered by `docs/guides/export-ifc-from-revit.md`. The loader
   already refuses `.rvt` with that exact instruction.
2. **After the first paying pilot asks for it:** a *thin* Revit add-in — one
   button, "Export IFC (Entropy preset) + submit" — that bakes the correct
   export settings so the firm can't get them wrong. Small, high-leverage,
   still not our moat.
3. **Only if a firm demands live round-tripping:** a real MCP/plugin that reads
   the model directly. Deprioritised — see why below.

## Why not the full MCP plugin (yet)

- **It's the authoring layer, which is commoditising and crowded.** revit-mcp,
  ZedMoster/revit-mcp, PiggyAndrew/revit_mcp, schauh11/revit-mcp-server, SOAR
  MCP, Nonica — the "MCP drives Revit" space already has many entrants this
  month. Our moat is the *check + licensed stamp*, not the bridge. (Same call
  we made on Kimi+Blender: docs/intel/kimi-k3-blender-mcp-mep-2026-08-01.md.)
- **It needs Revit running + Windows + a C#/.NET add-in + per-version upkeep.**
  Revit changes yearly (2025/2026/2027); a plugin is a maintenance tail we
  should not take on pre-revenue. The community itself flags write operations
  as *irreversible* (back up the .rvt first) — a bar we do not want to own.
- **It does not remove the real bottleneck.** The hard, defensible work is
  turning ECBC into machine-readable verified rules and getting a licensed
  engineer to stamp — none of which a Revit bridge touches. A slicker front
  door to an unverified schema is polish on the wrong end.

## Why the thin add-in (phase 2) is worth it *when* pilots pull

- It removes the single biggest ingestion failure we've seen: firms exporting
  the wrong IFC (no MEP, no IfcSpace) or handing us an `.rvt`/rendered PDF we
  can't read. One preset button fixes that at the source.
- It meets firms where they already work (inside Revit) without us owning the
  modeling logic.
- It's a few days of add-in work, not an open-ended MCP maintenance commitment.

## Decision rule

Do not build any Revit-side code until a pilot has (a) paid and (b) said "the
IFC export step is friction." Until then the one-pager is the product surface.
Our engineering time goes to the 2-person schema verification and the first
licensed-engineer stamp — the things that actually gate revenue.
