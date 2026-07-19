# Entropy — System Status

> Same discipline as `price_status` in the cost DB, applied to the whole
> system. Updated with every milestone. Do not round "partial" up to "live".

Last updated: 2026-07-19 (Milestone 2)

| Capability | Status | What is real vs not |
|---|---|---|
| ECBC §4 envelope checks | **live** | All 5 zones, 3 tiers. Values transcribed from ECBC 2017 but `verified: false` until 2-person check against the BEE PDF — reports carry a DRAFT banner until then |
| ECBC §6 lighting checks | **live** | 26 building types, building-area method. Same verification caveat |
| ECBC §5 HVAC checks | **live (subset)** | 5 clauses (COP, sizing, fan power, economizer). Chapter has more clauses; not yet encoded |
| §7 electrical, §8 renewables | planned | Not started, by design — depth before breadth |
| State amendments | **mechanism live, values empty** | Overlay system works; Telangana/Karnataka are stubs. BLOCKED on pilot-state confirmation from ops, then values entered with source citations |
| EnergyPlus simulation | **live** | Real annual runs (8,760 h), real ISHRAE weather (Delhi, Pune sourced; other zones fail honestly). v0 single-zone ideal-loads model with declared assumptions; EPI validated against DOE reference (166.3 in BAU band) and compliant sample (98.5 in efficient band) |
| IFC ingestion | partial | Opens IFC, extracts name/city. Envelope values NOT derivable from typical exports — they surface as NEEDS_DATA for human resolution |
| DWG / PDF ingestion | planned | Not started |
| NEEDS_DATA resolution | **live** | `entropy gaps` writes a gap file; humans fill value + source document; merge rejects values without provenance |
| Cost database | **structure live, data simulated** | 23-category schema, 5,000 simulated seeds. ZERO quoted/verified records — estimator withholds every simulated price from deliverables (code-enforced, tested) |
| Stamp workflow | **live** | State machine enforced in code: no delivery without stamp, only assigned engineer stamps, rework bumps revision. NO licensed engineer onboarded yet — all reports show sign-off PENDING |
| Full pipeline + report | **live** | `entropy run <building>` = ingest → check → simulate → cost → review → report. Dry-run artifact: `docs/evidence/dryrun-2026-07-19-report.txt` |
| Web portal | planned | Deliberately last (see docs/PLAN.md Sprint 3) |

## What the dry run proves
One command, real physics, honest output: EPI 98.5 kWh/m²·yr from a real
8,760-hour EnergyPlus run; a genuine deviation caught (LPD 9.84 vs office
limit 9.5); all simulated prices withheld; stamp PENDING; DRAFT banner
stating exactly why.

## Standing blockers (need humans, not code)
1. 2-person verification of schema values vs the official ECBC 2017 PDF
2. Pilot states named → state amendment values entered with citations
3. First licensed engineer onboarded → first real stamp
4. First supplier quotations → first `quoted` cost records
