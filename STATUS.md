# Entropy — System Status

> Same discipline as `price_status` in the cost DB, applied to the whole
> system. Updated with every milestone. Do not round "partial" up to "live".

Last updated: 2026-07-20 (Milestone 3)

| Capability | Status | What is real vs not |
|---|---|---|
| ECBC §4 envelope checks | **live** | All 5 zones, 3 tiers. Values transcribed from ECBC 2017 but `verified: false` until the 2-person check runs (`entropy verify-schema`) — reports carry a DRAFT banner until then |
| ECBC §6 lighting checks | **live** | 26 building types, building-area method. Same verification caveat |
| ECBC §5 HVAC checks | **live (subset)** | 5 clauses (COP, sizing, fan power, economizer). Chapter has more clauses; not yet encoded |
| §7 electrical, §8 renewables | planned | Not started, by design — depth before breadth |
| State amendments | **mechanism live + proven, values empty** | Overlay engine tested against a deliberately-fake `_test_dummy` fixture (nonsense 999 limits). Pilot states stubbed **with citations, zero values**: Haryana (HECBC 2022, HAREDA — citable), Maharashtra (Apr 2025 notification, legal status needs confirming), Telangana, Karnataka. Gujarat = **WATCHING** (not notified; national ECBC applies). Values only once the document is in hand |
| 2-person schema verification | **live** | `entropy verify-schema` records one named verifier + the source they checked; the flag flips only on a second distinct person. Refuses duplicate verifiers and sourceless claims. **Zero clauses verified so far** |
| EnergyPlus simulation | **live** | Real annual runs (8,760 h), real ISHRAE weather (Delhi, Pune sourced; other zones fail honestly). Both single-zone and multi-zone models |
| Multi-zone model | **live (v1)** | Perimeter/core, 5 zones, one ideal-loads system each. Interzone partitions adiabatic — declared in `MULTIZONE_ASSUMPTIONS` and printed into every report. Refuses plates too small to split. Measured: 97.5 vs 98.5 kWh/m²·yr single-zone on identical inputs |
| EPI sanity bands | **live (2 typologies)** | office + standalone_retail, each anchored to a measured DOE-reference run on Delhi weather (166.3 / 183.4 kWh/m²·yr). Unknown typologies return `no_band` — never a silent pass |
| IFC ingestion | **partial, real-file tested** | Tested against a real ArchiCAD export (FZK Haus). Extracts name; envelope values are not derivable from typical exports → they surface as NEEDS_DATA. Unknown city now **raises** instead of defaulting to Delhi (climate zone is never guessed) |
| DWG / PDF ingestion | planned | Not started |
| NEEDS_DATA resolution | **live** | `entropy gaps` writes a gap file; humans fill value + source document; merge rejects any value without provenance |
| Cost database | **structure live, data simulated** | 23-category schema, 5,000 simulated seeds, **zero quoted/verified records**. Estimator withholds simulated prices from deliverables (enforced + tested). `entropy quote` ingests a real quotation; refuses one with no source |
| Stamp workflow | **live, no engineer yet** | State machine enforced in code + `entropy review` CLI for the reviewer (assign / start / stamp / request-changes / deliver). Wrong-engineer stamps refused. **No licensed engineer onboarded** — every report shows sign-off PENDING |
| Full pipeline + report | **live** | `entropy run <building>` = ingest → check → simulate → cost → review → report (text + `--html`) |
| HTML report | **live** | Browser-openable render of the *same* PipelineResult — no second source of truth. Carries every honesty marker: DRAFT banner + reasons, per-clause verification flags, WITHHELD prices, engineer disclaimer |
| Web portal | planned | Deliberately last (see docs/PLAN.md Sprint 3) |

## Evidence artifacts
- `docs/evidence/smoke-2026-07-19.md` — simulation validation vs DOE references
- `docs/evidence/dryrun-2026-07-19-report.txt` — first end-to-end dry run
- `docs/evidence/dryrun-multizone-2026-07-20-report.txt` — multi-zone run
- `docs/evidence/dryrun-2026-07-20-report.html` — HTML deliverable

## Standing blockers (need humans or business events, not code)
1. **Pilot-state values** — Haryana/Maharashtra notification documents in hand, then transcribe + verify. Gujarat has nothing to encode yet
2. **2-person verification pass** over existing §4/§5/§6 values — the tool is ready, the review hasn't happened
3. **First licensed engineer onboarded** → first real stamp (`entropy review` is ready for them)
4. **First supplier quotations** → first `quoted` cost records (`entropy quote` is ready)
