# Entropy MVP Build Plan v1 (July 19, 2026)

Owner: Mithielesh (CEO). Team: Harshit (COO, India ops) + BITS CS/mech team.
Goal: a trustable, non-slop MVP — an internal pipeline that lets 2–3 people
deliver a real, engineer-stamped ECBC compliance report in 48 hours.
YC Fall 2026 application deadline: **July 27, 8pm PT** (submit July 25–26).

## What the MVP is — and is not

- IS: an internal pipeline (schema + checker + report) used by us to deliver
  pilot reports manually. Zappos principle: the customer sees a report, not
  software. The MVP proves the transaction, not the platform.
- IS NOT: a self-serve SaaS, a portal, a dashboard. Those come only after
  pilots demand them (Sprint 3+).

## Why this is defensible (research findings)

- No open-source ECBC compliance tool exists. Only prior art: one 2019 IBPSA
  paper proving feasibility; California's CBECC as architecture reference
  (rules DB + building model + compliance report).
- All plumbing exists as maintained open source: eppy (EnergyPlus scripting),
  honeybee-energy (model translation), genEPJ (100+ prebuilt E+ functions),
  IfcOpenShell (IFC parsing). We only build the ECBC rules layer — the moat.
- Competitor: Endra ($75M, a16z, Stockholm) sells design software to MEP
  consultants. We sell the stamped compliance deliverable to developers.
  Tool vs deliverable.

## Trust architecture (anti-slop, enforced in code)

1. Deterministic verdicts — LLM never decides pass/fail (see CLAUDE.md rule 1)
2. Every verdict cites clause + table; auditable against the printed code
3. Golden fixtures with hand-derived answers gate all changes
4. `verified: false` on every schema value until 2-person verification
5. Missing data → NEEDS_DATA, never defaulted
6. Reports carry reviewer name, licence no., revision log; DRAFT banner
   until schema verified
7. Security: client drawings never in repo; secrets server-side; RLS on
   before any portal exists

## Sprints

### Sprint 0 — now → July 27 (YC application week)
- [x] Repo scaffold, §4 envelope schema (draft), deterministic checker,
      text report, CLI, 4 golden tests — DONE July 19
- [x] §6 lighting schema + checker (LPD limits, building-area method) —
      DONE July 19 (26 building types × 3 tiers, Tables 6-1/6-2/6-3)
- [x] Excel deliverable (openpyxl), branded per report-tone rules —
      DONE July 19 (`--xlsx` flag on the CLI)
- [ ] One real building through the pipeline (Harshit sources drawings)
- [ ] Screen-record pipeline run → YC demo field
- [ ] Humans verify §4 values vs ECBC 2017 PDF (flip verified flags)
- [ ] YC app submitted July 25–26 + 1-min founder video (founders talking,
      no demo footage, no script — bullets only)

Velocity IS the traction story (Homoky template: commits + releases since
day 0). Keep commits small and continuous.

### Sprint 1 — weeks 2–4
- IFC ingestion via IfcOpenShell → Building model
- EnergyPlus lane via eppy (engine/simulate/runner.py interface is fixed)
- Full §4 + §6 coverage, all 5 climate zones
- Report v2: PDF with Entropy brand (Inter, #0D2E36, consultancy-grade)
- Golden fixtures: 3 reference buildings, hand-calculated

### Sprint 2 — weeks 5–8
- §5 HVAC (comfort systems & controls)
- Whole-building performance path (EPI vs baseline) for non-prescriptive cases
- First PAID pilot delivered through the pipeline (50% advance — always)
- Licensed engineer reviews and stamps report #1

### Sprint 3 — month 3+
- Portal only when pilots demand: upload/status/report + advance payment.
  Stack: Next.js + Supabase (RLS from migration #1) + Vercel.
  Prototype fast, then harden — never ship the prototype.

## Platform decisions (researched, settled)

- Editor: VS Code + Claude Code extension (agent handles pipeline/tests/
  architecture; familiar editor for the team). No Cursor/Lovable/Bolt needed.
- Language: Python for the whole pipeline (energy-modeling corpus is Python).
- Infra cost until pilot revenue: ~₹0 (OSS + free tiers).

## Division of labor

| Who | Owns |
|---|---|
| Mithielesh | ECBC schema (the moat), product decisions, YC app |
| Tech co-founder (CS, TBD name) | Repo, pipeline glue, tests — commits under his name |
| Harshit | Real building drawings, licensed engineer shortlist, pilot pipeline |
| Mech team | Hand-verification of schema values + golden fixture calcs |

## Definition of done for the MVP

One real building's drawings → pipeline → clause-cited report → reviewed by
a named licensed engineer → delivered to the building owner. When that has
happened once for money, the MVP is done and the pre-seed narrative writes
itself.
