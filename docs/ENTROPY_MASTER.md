# ENTROPY — Master Document
### Everything: company, strategy, research, build plan, status
**Compiled July 19, 2026 · Single source of truth · Supersedes conflicting figures elsewhere**

---

## 1. What Entropy is

**Entropy** (renamed from BuildAI, July 18 2026) is an AI-native MEP compliance
studio. A developer uploads building drawings (IFC/DWG/PDF); Entropy runs an
AI-assisted pipeline — geometry ingestion → EnergyPlus simulation →
clause-by-clause code check → licensed engineer review — and returns a
**permit-ready MEP compliance package in 48 hours instead of 6 weeks**.

- We sell **compliance velocity** (the stamped deliverable), not software seats.
- One-line pitch: *"We are a services company building software — not a SaaS
  company doing services."*
- Traditional MEP compliance: ~6 weeks, ₹10–20L, 10–20% rework.
  Entropy: 48 hours, ₹5–15L, engineer-signed.

**Team (July 19, 2026):**
| Who | Role | Location |
|---|---|---|
| Mithielesh Babu | CEO — domain, ECBC schema, product | Melbourne (RMIT) from ~Aug; flies to India monthly (~₹3L/yr) |
| Harshit Saini | COO — India ops, pilots, engineer network | India (BITS Pilani) |
| BITS CS/mech team | Engineering; technical co-founder TBD from among them | Pilani |
| ~~Yuva~~ | OUT (July 19) | — |

---

## 2. Strategy (v3 corrected model — this section wins over any older figure)

**Market sequence:** India (ECBC 2017 / Eco Niwas, beachhead — no AI-native
incumbent focused on ECBC depth) → Australia Month 18–24 (NABERS,
assessor-partner model ~60/40, premium *speed* positioning at AUD $12–18K —
NOT cost arbitrage; assessor site visit means India team cannot do 80%) →
USA Year 4+ only, gated on Australia cash-flow positive. **Don't raise
Australia in the pre-seed pitch unless asked.**

**Pre-seed ask: ₹65L**, 12-month runway to prove the model, then Seed ₹3–5Cr.

| Use of funds | ₹ |
|---|---|
| India GTM Lead (founder proxy on ground, 1–2% equity) | 15L |
| 2 MEP engineers (1 senior + 1 junior) | 16L |
| 1 software engineer (MVP hardening, not platform) | 10L |
| Freelance stamp-network setup | 3L |
| GRIHA / insurance / legal | 3L |
| 5 pilots @ ₹2L | 10L |
| 3-month cash buffer | 8L |

**Stamp-as-a-Service (the scaling fix):** 2 salaried engineers cap at ~70
packages/yr. A network of 20+ freelance licensed engineers paid per stamp
(₹5–15K) supports ~700/yr. The throughput ceiling becomes the scaling
mechanism.

**Corrected financials (services multiple, 3–5x EBITDA — never claim SaaS
before Yr 3):** Yr1 ₹60L (5 pilots + 1 retainer) → Yr2 ₹1.8Cr (50 projects,
stamp network) → Yr3 ₹3.5Cr (150 projects, SaaS beta) → Yr5 ₹8Cr.

**Cash rule:** 50% advance on every project, milestone billing, ≤30% pipeline
concentration in one developer group. Indian payment cycles run 120–180 days;
without advances the company hits the cash death zone by ~Month 6.

**Milestones (12 months):** 5 pilots delivered · 1 retainer signed · ECBC rule
engine v1 · 10 stamp partners recruited.

---

## 3. Competition (verified July 19, 2026)

**Endra** — the threat: $75M raised in ~13 months; a16z-led $50M Series A
(June 1 2026, Notion Capital + Norrsken); **Stockholm** HQ; founders Lindgren
& Juric with deep MEP-consulting roots + ex-Goldman engineers. Product:
**AI automation of MEP consultants' design work** (Revit-integrated; claims
12x minimum efficiency, 100% pilot→paid conversion, 10-week UK project in
8 hours). ⚠️ Never pitch Endra as "architecture/schematic only" — they ARE
an MEP company; that claim is falsifiable in one search.

**Surviving differentiation:** Endra sells *software to consultants*; Entropy
sells the *finished, stamped compliance package to developers*. Tool vs
deliverable. Plus: ECBC clause depth (5 climate zones, state amendments),
licensed stamp network (legal requirement software can't bypass), India cost
database. Defense window before Endra enters India: **12–18 months**.

Others: cove.tool/IES/Autodesk Forma are design tools, US/AU-centric, none
combine MEP + compliance + engineer sign-off. Traditional consultancies are
the real incumbent — slow, expensive, no guarantee.

---

## 4. Research findings (three /last30days + web passes)

### 4a. How people vibe-code B2B SaaS (July 2026 pulse)
- **Standard stack chosen for AI, not taste:** Next.js + Supabase + Stripe +
  Vercel with Claude Code as builder — because those layers have the largest
  AI training corpus and most stable APIs. Supabase MCP lets Claude query real
  schema. Build order: prototype → git/architecture → schema → APIs → auth →
  payments → deploy.
- **Tool verdicts:** Claude Code 9/10 (if you can code), Lovable 6/10 (if you
  can't), Bolt 5/10 (prototypes only; avoid for production, same for v0).
  Meta-workflow: prototype in Lovable/Bolt → harden in Claude Code/Cursor.
- **The cleanup economy:** r/vibecoding's top thread (1,183 pts): "same 7
  problems in every vibe-coded app." "Vibe coding feels fast because you're
  measuring the wrong thing."
- **Security is the killer:** ~380K exposed AI-built apps; Moltbook leaked
  1.5M tokens (client-side Supabase key, RLS off); ~70% of Lovable apps have
  RLS disabled; 62% of AI-generated code ships with vulnerabilities.
  For a compliance brand, one leak is terminal.
- **What actually ships:** small, niche, solo micro-SaaS with AI as labor
  multiplier — not "AI builds your startup."

### 4b. How people get into YC (July 2026 pulse)
- ~40% of accepted companies are idea-stage, zero revenue. **Vagueness
  rejects, not missing traction.** Winning formula: founder-market fit +
  specific painful problem + one unique insight + evidence of speed.
- **Velocity is legible traction** (Homoky template: published his Spring-26
  app — 35 users, 0 paying, led with 1,389 commits / 52 releases since his
  prior rejection). Prototype + credible technical team can beat traction.
- Seibel canon: lean MVP, talk to users, launch fast, "fix the f***ing
  screwdriver" (solve the customer's actual immediate problem).
- Scrappy-MVP canon: Twitch = camera on a head; Zappos = photos of shoes they
  didn't own. **The MVP proves the transaction, not the tech.**
- Video: 1 minute, founders talking only, no demo footage (demo has its own
  field), no script. Apply days early — review is rolling.
- YC reality checks for us: founder blob ≠ cap table (2–4 named founders);
  in-person core preferred (BITS crew co-located = our answer); Fall batch
  (Oct–Dec, SF) collides with RMIT sem 1 — this application is a rep, the
  real shot is Winter/Spring 2027 with pilots delivered.

### 4c. Ecosystem scan (GitHub / academic)
- **No open-source ECBC compliance tool exists.** Only prior art: IBPSA 2019
  paper proving ECBC baseline automation is feasible. The gap is our moat.
- Reference architecture: California's **CBECC** (rules DB + building model +
  compliance analysis + report).
- All plumbing exists as maintained OSS: **eppy** (EnergyPlus IDF scripting),
  **honeybee-energy** (model translation, OpenStudio SDK), **genEPJ** (100+
  prebuilt E+ modification functions), **IfcOpenShell** (IFC parsing).
  We only build the ECBC rules layer + glue.

---

## 5. MVP build plan

### What the MVP is (Zappos principle)
An **internal pipeline** that lets 2–3 people deliver a real, engineer-stamped
ECBC compliance report in 48 hours. Customer sees a report, never software.
NOT a portal, NOT self-serve SaaS (that's Sprint 3+, only when pilots demand).

### Architecture (repo: github.com/mithi-ascnd/entropy — private, live)
```
schema/                THE MOAT — machine-readable ECBC 2017
  zones.json           39 cities → 5 climate zones
  ecbc/envelope.json   §4: roof/wall/fenestration U, SHGC, WWR — 3 tiers
  ecbc/lighting.json   §6: LPD limits            (Sprint 0, next)
  ecbc/hvac.json       §5: comfort systems       (Sprint 2)
engine/                Python pipeline — deterministic
  ingest/              IfcOpenShell → Building model   (Sprint 1)
  simulate/            eppy → EnergyPlus → EPI         (Sprint 1)
  check/               clause checker                  (LIVE)
  report/              text now; Excel + branded PDF   (partial)
tests/                 golden fixtures                 (LIVE, 4 passing)
portal/                Next.js + Supabase + Vercel     (Sprint 3 only)
```

### Trust architecture (anti-slop, enforced by code + CLAUDE.md)
1. **No LLM in the verdict path** — pass/fail is a pure function of
   (building, schema). AI only extracts inputs and drafts prose.
2. **Every verdict cites clause + table** ("ECBC 2017 4.3.1, limit 0.33,
   actual 0.31 → PASS") — auditable against the printed code.
3. **All compliance numbers live in schema JSON**, never in Python.
4. **Missing input = NEEDS_DATA**, never defaulted (test-enforced).
5. **verified:false on every schema value** until 2-person verification
   against the official BEE PDF; report carries a DRAFT banner until then.
6. **Golden fixtures** with hand-derived answers gate every change.
7. **Reports look like a 20-year-old consultancy** — Inter, #0D2E36, plain
   tables, reviewer name + licence + revision log. No emoji, no gradients,
   no "AI-powered," no em-dashes.
8. **Client drawings never in the repo**; secrets server-side; RLS on before
   any portal exists.

### Sprints
- **Sprint 0 (→ July 27, YC week):** ✅ scaffold + §4 schema + checker +
  report + CLI + 4 golden tests (shipped July 19). Remaining: §6 lighting,
  Excel deliverable, one real building through the pipeline (Harshit sources
  drawings), screen-recorded demo, humans verify §4 values, YC app submitted
  July 25–26 + 1-min video.
- **Sprint 1 (wk 2–4):** IFC ingestion, EnergyPlus lane, all 5 zones,
  branded PDF, 3 golden buildings.
- **Sprint 2 (wk 5–8):** §5 HVAC, whole-building performance path, first
  PAID pilot (50% advance), engineer stamps report #1.
- **Sprint 3 (mo 3+):** portal (upload/status/report/advance payment) —
  Next.js + Supabase (RLS from migration #1) + Vercel.

### Platform (settled)
- **VS Code + Claude Code extension** for everyone (agent for pipeline/tests/
  architecture; CLAUDE.md auto-loads the rules into every session).
- **Python** end-to-end for the pipeline (energy-modeling corpus is Python).
- **Cost until pilot revenue ≈ ₹0** (OSS + free tiers + Claude subscription).

### Definition of done
One real building's drawings → pipeline → clause-cited report → reviewed and
stamped by a named licensed engineer → delivered to the owner **for money**.
Once, and the pre-seed narrative writes itself.

---

## 6. Applications

| | YC Fall 2026 | RMIT LaunchHUB |
|---|---|---|
| Deadline | **July 27, 8pm PT** (submit 25–26; rolling) | Open now (16th cohort) |
| Framing | Full-stack AI eating the $150B MEP services market; India wedge; data flywheel → software margins; services revenue = GTM | Impact: 76% of India's emissions live in buildings; Entropy makes green compliance 20x faster |
| Gates | 2–4 named founders + equity; who codes; 1-min video (founders only) | Mithielesh enrolled at RMIT; RMIT founder holds equal/combined-majority stake |
| Reality | Batch Oct–Dec SF collides with RMIT sem 1 → this is a rep; real shot Winter/Spring 27 with pilots | Genuine near-term money ($20K equity-free) + the place to find the Melbourne builder |

**Blocker for both: formalize founders + equity split.** Recommended: 3
founders (Mithielesh CEO / Harshit COO / one CS technical co-founder), rest
early team.

---

## 7. Current status (July 19, 2026)

- ✅ Repo live: `github.com/mithi-ascnd/entropy` (private) — 5 commits,
  4/4 tests, working CLI producing clause-cited reports. Harshit
  (Harshit-sys169) invited with write access.
- ✅ Waitlist site (Framer, "compliance velocity" story, Framer-native email
  form) — built; **needs Publish**.
- ✅ Strategy docs: `~/Downloads/Entropy_Global_Expansion_Strategy.md` +
  `Entropy_Global_Strategic_Playbook.md` (v2 revision notes + v3 corrected
  model + verified Endra facts).
- ⚠️ 26 infographic PNGs in ~/Downloads still say "BuildAI" — regenerate
  before external use; graphic 21's Endra row is factually wrong.

**Open items:** founders/equity on paper · §4 schema verification ·
one real building's drawings · licensed engineer #1 shortlist · YC app +
video by July 26 · publish waitlist site · CS guys' GitHub invites ·
technical co-founder named.
