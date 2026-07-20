# RMIT LaunchHUB Pre-Accelerator — Application (2026 Sem 2, #19)
### Prepared July 20, 2026. Form cannot be saved — paste from here.
### Filler must be Mithielesh (the RMIT-affiliated founder = main contact).

---

## SECTION 1 — Startup Details

**Startup name:** Entropy

**Brief description (50 words max):** *(48 words)*
> Entropy turns building-code compliance from a six-week engineering bottleneck into a 48-hour service. Developers upload drawings; our simulation pipeline checks every clause of India's building energy code, and a licensed engineer reviews and stamps the result. Energy-efficient buildings become the cheap, fast option instead of the expensive one.

**Town/city:** Melbourne
**State:** VIC
**Postcode:** 3000 *(use your actual Melbourne postcode once you have your address; 3000 = CBD/RMIT precinct)*

**Registration status:** Unregistered *(FAQ confirms this is fine; incorporation expected by end of the 12-week program — which matches our plan)*

**ABN:** No **ACN:** No

**Website:** ⚠️ BLOCKER — the Framer site must be PUBLISHED before submitting, then paste the live URL here.
**LinkedIn / Instagram / Facebook / TikTok:** leave blank (we deliberately have no social accounts yet — do not create empty ones for this form)

**Logo:** upload `~/Downloads/Subtract.svg` (or export as PNG if the form rejects SVG)

**Industry:** select whatever maps closest to **CleanTech / Sustainability** and/or **Construction & Property**. If multi-select, pick both.

---

## SECTION 2 — Applicant Details (Mithielesh)

Name, email, mobile: yours.
**RMIT affiliation:** Current student *(you must be enrolled by Bootcamp — if the dropdown has "commencing student," pick that)*
**LinkedIn:** your profile URL if you have one.
Q8–10 (demographics): personal — answer as you choose; they're optional-confidential.

---

## SECTION 3 — Program Application Questions

**Q1. Applying as a group?** Yes — one co-founder: Harshit Saini. ⚠️ You'll need his email; he gets sent a contact form he must complete.

**Q2. IP another organisation might claim?** No.
*(If a text box appears: "Our engine is built in-house. We use EnergyPlus (US DOE, open source) and open-source libraries under their permissive licences as runtime tools; our rule schemas, cost database, and workflow code are original work owned by the founders.")*

**Q3. Problem, for whom, why current solutions insufficient (200 words):** *(~185 words)*
> India must build roughly 70% of its 2047 building stock in the next two decades, and every one of those buildings' lifetime energy use is largely locked in by its mechanical, electrical and plumbing (MEP) design. Today that design-and-compliance cycle is manual: a commercial package takes about six weeks, costs ₹10–20 lakh, and carries 10–20% rework because compliance with India's Energy Conservation Building Code (ECBC) is checked at the end instead of designed in. Buildings already account for around 40% of India's carbon footprint.
>
> The pain lands on three groups: real-estate developers and EPC contractors, who absorb rework and permit delays; corporate facility teams with board-level ESG mandates needing auditable compliance across sites; and ultimately the occupants who inherit 30–50 years of avoidable energy bills.
>
> Existing options fail them. Traditional consultants are slow and check compliance last. Global tools (Autodesk Forma, Cove.tool, IES VE) are built for US or Australian codes with no ECBC calibration, no India cost data, and none carry the licensed engineer sign-off a permit actually requires. The same structural gap exists in Australia's NABERS/Section J regime — our expansion market from Melbourne.

**Q4. How your solution addresses it, fit + innovation (100 words):** *(~95 words)*
> Entropy is a four-stage pipeline: upload drawings (IFC/DWG/PDF) → simulate (EnergyPlus calibrated to India's five climate zones) → check every ECBC clause deterministically against a machine-readable rule schema → licensed engineer reviews and stamps. Permit-ready in 48 hours at roughly half consultant cost.
>
> Two innovations: compliance is designed in from the start, not audited at the end; and our "stamp-as-a-service" model pays freelance licensed engineers per review, so throughput scales with demand instead of capping at what salaried engineers can process. AI removes the bottleneck in front of engineers — it never replaces their judgment or signature.

**Q5. Spoken to users? What did you learn (100 words):** *(~95 words — HONEST version)*
> Our discovery so far is early-stage and India-side: conversations through BITS Pilani's incubator network (PIEDS) and The Sustainability Mafia's climate-founder community, which selected and mentors us. Three consistent learnings: developers see compliance as a permit-delay risk, not a sustainability opportunity — speed sells, carbon is the by-product; mid-size firms skip optimisation because consulting is priced for large developers; and engineers will engage with AI-prepared packages only if every number is traceable to a code clause. That third insight now defines our architecture: every verdict cites its ECBC clause. Structured Melbourne customer discovery is a key goal for this program.

**Q6. Prototype/MVP progress + technical validation (100 words):** *(~98 words)*
> A working pipeline exists in code (28 automated tests): a machine-readable rule engine covering ECBC's envelope, HVAC and lighting chapters across all five climate zones; real annual EnergyPlus simulation using ISHRAE weather data; a cost-database architecture; and a code-enforced engineer sign-off workflow. We validated simulation output against a published US DOE reference building (166 kWh/m²·yr in New Delhi — inside the documented business-as-usual band) and ran a full end-to-end dry run producing a clause-cited compliance report that correctly caught a lighting-power deviation. Not yet validated: a paid pilot against a live developer deadline — that is the next step.

**Q7. Visual upload:** use the pipeline one-pager (ask Claude to generate: the 4-stage diagram + a page of the actual dry-run report — real artifact beats mockup).

**Q8. Target market + why (100 words):** *(~93 words)*
> Beachhead: mid-size Indian real-estate developers and EPC contractors on ECBC-notified commercial projects — a segment priced out of six-figure consulting but legally required to comply. India adds this demand faster than anywhere on earth, and our founding team's network there (BITS Pilani, incubator, climate-founder community) makes it accessible now.
>
> Expansion, driven from Melbourne: Australia's NABERS and Section J regime has the same structure — mandatory performance codes, an assessor bottleneck, no AI-native localised tooling. Being based at RMIT puts us inside Australia's most concentrated ESD-consulting market to validate that expansion during this program.

**Q9. Revenue model (100 words):** *(~85 words)*
> Fee-for-service per compliance package (₹5–15 lakh in India depending on project size), with 50% advance — cash-flow discipline built in from project one. Repeat developers convert to annual retainers. Freelance licensed engineers are paid per stamp (₹5–15k), making our largest cost variable rather than fixed: gross margin improves with volume instead of eroding.
>
> Year-one target is deliberately small and real: five paid pilots and one retainer (~₹60 lakh revenue). Later: self-serve software tiers for consultants, and NABERS-market pricing in Australia at AUD 12–18k equivalent packages.

**Q10. Traction to date (100 words):** *(~96 words — HONEST: no fake pilots)*
> Pre-revenue; our traction is built product and ecosystem validation. Working end-to-end pipeline: real annual EnergyPlus runs on real Indian weather data, a clause-cited compliance report generator, and a first full dry-run artifact — all public in our repository with 28 passing tests, built in under two weeks. Selected and mentored by The Sustainability Mafia (India's climate-founder collective); incubation access through PIEDS, BITS Pilani's technology business incubator. Waitlist site live with pilot slots open. Next milestone, already scoped: first three paid pilot projects in India, and Melbourne ESD-consultancy discovery interviews through this program.

**Q11. Positive impact + how (100 words):** *(~92 words)*
> Buildings are ~40% of India's carbon footprint, and 70% of its 2047 stock is unbuilt — the largest single window anywhere to lock efficiency in rather than retrofit it later. Entropy makes the compliant, efficient design the *default* by making it the fastest and cheapest option: every package we deliver is ECBC-optimised at design stage, cutting lifetime operational energy for buildings that will stand 50 years.
>
> Socially, halving compliance cost brings efficient design to mid-size developers who currently skip it, and our per-stamp model creates flexible income for licensed engineers beyond metro salaried roles.

**Q12. SDGs (select up to 2):** **SDG 11** (Sustainable Cities and Communities) + **SDG 7** (Affordable and Clean Energy). *(SDG 13 Climate Action is defensible as a swap for 7, but 7+11 map tightest to energy codes and buildings.)*

**Q13. Why the right team (100 words):** *(~95 words)*
> We are two BITS Pilani engineers who sit exactly where this problem lives. Mithielesh (CEO, mechanical engineering; commencing at RMIT Melbourne) owns the domain core — the machine-readable ECBC rule schemas — and has led the technical build. Harshit (COO) runs India operations: developer pilots, the licensed-engineer network, and state code coverage, on the ground where our first customers are. Between us: the domain knowledge to encode building codes, demonstrated velocity (working pipeline in two weeks), the India network to reach customers now, and a Melbourne base to open the Australian market — a two-country founding footprint by design.

**Q14. Founder commitment (50 words):** *(~44 words — HONEST)*
> Both founders treat Entropy as their primary professional commitment alongside final-stage studies. Mithielesh drives product and the Australian market from Melbourne; Harshit runs India operations day-to-day. All non-classroom working time is Entropy; both go full-time on graduation, sooner if funded.

**Q15. Funding received (50 words):**
> No external funding or investment to date. Entirely bootstrapped; our build stack is deliberately near-zero-cost (open-source simulation tools, free-tier infrastructure). We are preparing a pre-seed raise (~₹65 lakh / ~AUD 120k) to fund first pilots and two MEP engineering hires.

**Q16. What you hope to gain + what keeps you awake (100 words):** *(~99 words)*
> Three things: structured customer discovery in Melbourne — we want the program to pressure-test whether Australia's NABERS/Section J market pulls as hard as our research says; a coach who has sold into conservative, risk-averse industries; and the RMIT network — ESD consultants, sustainable-building researchers, and our likely first Australian design partners.
>
> What keeps us awake: trust. Our product asks licensed engineers to stamp AI-prepared work and developers to bet permit timelines on two students. Converting technical honesty — every number traceable to a clause — into commercial trust with our first paying customer is the hardest problem we face.

**Q17. Contribution to the Activator community (100 words):** *(~90 words)*
> We'll give back what we're best at: practical AI-assisted building — we went from empty repository to a tested, working simulation pipeline in two weeks on near-zero budget, and we'll run an honest show-and-tell on exactly how, including what failed. We bring India market knowledge for any founder eyeing South Asia, energy/climate domain depth in the built environment, and two founders who default to sharing playbooks openly (our system-status docs are radically transparent by design). And we'll be in the coworking space — cohort energy compounds, and we intend to add to it.

---

## PRE-SUBMIT CHECKLIST (blockers first)
1. ⚠️ **Publish the Framer site** → paste live URL in Section 1
2. ⚠️ **Harshit's email address** ready (Q1 sends him a form — tell him to complete it same-day)
3. ⚠️ **Your RMIT enrollment status** — you must be affiliated; if your student ID isn't active yet, email hello.activator@rmit.edu.au first and ask whether "commencing Sem 2 student" qualifies for this intake (their FAQ is silent on commencing)
4. **Equity**: eligibility requires the RMIT founder holding *equal or combined majority*. A 50/50 split with Harshit satisfies "equal." Have that agreed before Bootcamp.
5. Logo file exported (PNG fallback)
6. Q7 visual: generate the pipeline one-pager
7. **Commitment check before you submit**: program = 12 weeks, all sessions in person in Melbourne + 2 Bootcamp evenings + Pitch Night wk 12. Only apply if your Sem 2 timetable can absorb that.
