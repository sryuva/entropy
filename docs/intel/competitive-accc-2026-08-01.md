# Competitive teardown: automated code-compliance checking (ACCC)

Date: 2026-08-01. From a `/last30days` sweep + web research on the Revit-MCP /
AI-BIM / compliance-checking space. Honesty rule applies: claims below are from
public vendor/marketing/academic sources, not verified hands-on.

## The two different fights (don't conflate them)

1. **Model authoring** — AI builds/edits the BIM model (Revit MCP, Kimi+Blender,
   pyRevit+Claude Code). Commoditising, crowded. **Not our fight.** Their output
   is our input.
2. **Compliance checking (ACCC)** — take a model, check it against a code,
   report. **This is Entropy's fight.** The players below live here.

The academic framing (arXiv 2506.20551; IEEE/ScienceDirect ACCC reviews) breaks
ACCC into four stages: **rule interpretation → model prep → rule execution →
rule reporting**, and names the bottleneck as *converting human-readable code
into machine-readable rules*. That bottleneck is exactly the verified ECBC
schema Entropy already built.

## The field

| Tool | What it is | Codes | Stamp? | Sim? | India ECBC? |
|---|---|---|---|---|---|
| **Solibri** | Mature rule-based IFC model checker (clash + rulesets), enterprise, Nordic origin | Configurable rulesets, general | No | No | No |
| **Autodesk Model Checker** | Free Revit add-in, config-file checks | US-centric, custom configs | No | No | No |
| **UptoCode** | AI checker; reads PDF drawing sets AND IFC/BIM; "check against any regulation you upload" | IBC/ADA/NEC/NFPA, upload-your-own | No | No | Not tuned/verified |
| **UpCodes / ICC Digital Codes** | Code *research* (searchable code text), some checking | US codes | No | No | No |
| **Entropy** | Permit-ready **compliance package** (deliverable, not software) | **ECBC 2017 + state overlays**, deterministic verified schema | **Yes — licensed engineer** | **Yes — real EnergyPlus** | **Native** |

## Where Entropy is differentiated

1. **ECBC-native + India ground game.** No listed tool is built for India's
   ECBC 2017 (or state codes: Haryana HECBC 2022, Telangana TSECBC, etc.).
   Our verified schema + India licensed-engineer network + BITS/PIEDS access is
   the moat none of them have.
2. **The stamp is the product.** Solibri/UptoCode sell *software that flags
   issues*; the developer still has to hire an engineer to certify. Entropy
   sells the finished, licensed-engineer-**stamped** package. We collapse two
   line items (tool + consultant) into one deliverable.
3. **Energy simulation, not just rule matching.** We run real annual EnergyPlus
   for the whole-building performance path; the rule-checkers don't simulate.
4. **Radical honesty / provenance.** Every value carries a source; unverified
   values force a DRAFT banner; nothing ships without a stamp. That is a *trust*
   product, and trust is the thing the whole AI-BIM demo wave visibly lacks
   ("lmao they never show you the result").

## Where they are ahead / the real risks

- **Model-checking maturity.** Solibri has years of hardened IFC rule execution
  and clash detection; our checker is young and single-building-level.
- **"Upload any regulation" is a moat threat.** UptoCode's pitch is regulation-
  agnostic. If they (or Solibri via a partner) load a decent ECBC ruleset, they
  encroach — *without* our verification discipline or the stamp, but with more
  polish. Our defence is depth (verified ECBC + state overlays + simulation) and
  the licensed-stamp deliverable they don't offer.
- **They read IFC natively and at scale.** Our ingestion is IFC-only and early;
  DXF/PDF still refused. Not a differentiator for us yet.

## Positioning line

Solibri/UptoCode/Model Checker automate *the check* and hand you a report to act
on. The Revit-MCP crowd automates *the drawing*. Entropy is the only one that
takes it the last mile India actually requires: **ECBC-verified, energy-
simulated, and stamped by a licensed engineer — a permit-ready package, not
software.** Compete on depth + the stamp, never on model-checker breadth.

## Watch-items
- UptoCode adding an ECBC/India ruleset.
- Solibri or Autodesk localising for Indian codes.
- Any ACCC tool adding a licensed-sign-off / stamp offering (that's the direct
  hit on our deliverable model).
