# Entropy — System Status

> Same discipline as `price_status` in the cost DB, applied to the whole
> system. Updated with every milestone. Do not round "partial" up to "live".

Last updated: 2026-07-22 (Milestone 4)

| Capability | Status | What is real vs not |
|---|---|---|
| ECBC §4 envelope checks | **live** | All 5 zones, 3 tiers. Values transcribed from ECBC 2017 but `verified: false` until the 2-person check runs (`entropy verify-schema`) — reports carry a DRAFT banner until then |
| ECBC §6 lighting checks | **live** | 26 building types, building-area method. Same verification caveat |
| ECBC §5 HVAC checks | **live (subset)** | 5 clauses (COP, sizing, fan power, economizer). Chapter has more clauses; not yet encoded |
| ECBC §7 electrical checks | **live** | 8 tier-based clauses (transformer/DG star rating, motor IE class + oversizing, power factor, distribution loss, feeder/branch voltage drop). Transcribed directly from the ECBC 2017 §7 text (via HECBC 2022 primary doc). Zone-independent. UPS (size-banded) + check-metering (boolean matrix) deferred, not mis-encoded. `verified:false` |
| ECBC §7.2.8 renewable checks | **live (partial)** | Tier renewable-contribution requirement (N/A at ECBC, ≥2% ECBC+, ≥4% Super). Building-type higher thresholds (3%/6%) and the REGZ min() area rule flagged + deferred, not approximated. (Honest note: ECBC 2017 has no numeric Ch 8; renewables are §7.2.8.) `verified:false` |
| State amendments | **3 sourced (no numeric deltas), 2 stubbed, 1 watching** | Haryana/Karnataka/Telangana **sourced** from primary/official records: all adopt ECBC 2017 technical limits with **no numeric changes**, so overrides stay empty; real deltas are administrative and cited (climate zone, applicability thresholds, nodal agency). HECBC 2022 primary doc read directly. Maharashtra still stubbed (no MEDA reply). Gujarat = **WATCHING** (still unnotified as of 2026-07-22). Overlay mechanism proven against `_test_dummy`. `verified:false` throughout |
| 2-person schema verification | **live + worklist** | `entropy verify-schema` records one named verifier + source; flag flips only on a second distinct person. `entropy verify-status` lists every clause across all chapters + state files with its check state (0/2, 1/2, verified, NO SOURCE) so the two reviewers can divide the work. **Zero clauses verified so far.** A national roof ECBC+/Super discrepancy was found during sourcing and flagged (docs/evidence/schema-findings-2026-07-22.md), not silently changed |
| EnergyPlus simulation | **live** | Real annual runs (8,760 h), real ISHRAE weather (Delhi, Pune sourced; other zones fail honestly). Both single-zone and multi-zone models |
| Multi-zone model | **live (v1)** | Perimeter/core, 5 zones, one ideal-loads system each. Interzone partitions adiabatic — declared in `MULTIZONE_ASSUMPTIONS` and printed into every report. Refuses plates too small to split. Measured: 97.5 vs 98.5 kWh/m²·yr single-zone on identical inputs |
| EPI sanity bands | **live (2 typologies)** | office + standalone_retail, each anchored to a measured DOE-reference run on Delhi weather (166.3 / 183.4 kWh/m²·yr). Unknown typologies return `no_band` — never a silent pass |
| IFC ingestion | **partial, real-file tested** | Tested against a real ArchiCAD export (FZK Haus). Extracts name; envelope values are not derivable from typical exports → they surface as NEEDS_DATA. Unknown city now **raises** instead of defaulting to Delhi (climate zone is never guessed) |
| DWG / PDF ingestion | **decided, not built** | Recommendation written (docs/decisions/dwg-pdf-ingestion.md): standardise on **DXF via ezdxf** (no native DWG), **structured PDF via pymupdf as a human assist**, **refuse scanned PDFs** rather than OCR-guess. Build order DXF → vector-PDF → never scan-as-authority. No parsing code yet, by design |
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
- `docs/evidence/schema-findings-2026-07-22.md` — national roof value discrepancy (for verifiers)
- `docs/decisions/dwg-pdf-ingestion.md` — DXF/PDF ingestion recommendation

## Standing blockers (need humans or business events, not code)
1. **2-person verification pass** — now the single biggest lever. Run `entropy verify-status` for the worklist; start with the roof discrepancy in schema-findings-2026-07-22.md, then §4/§5/§6/§7. The tool is ready; the review hasn't happened (0 clauses verified)
2. **Maharashtra status** — no MEDA reply yet; stays stubbed until final/draft is confirmed. **Gujarat** still unnotified (national ECBC applies)
3. **First licensed engineer onboarded** → first real stamp (`entropy review` is ready for them)
4. **First supplier quotations** → first `quoted` cost records (`entropy quote` is ready)
5. **DWG/PDF** — decision made; DXF-via-ezdxf implementation is the next ingestion build when prioritised
