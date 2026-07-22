# Schema findings — Milestone 4 state sourcing (2026-07-22)

While sourcing the Haryana overlay against the primary HECBC 2022 document
(which reproduces the national ECBC 2017 envelope tables verbatim), a
discrepancy surfaced in our **national** `schema/ecbc/envelope.json`. Recording
it here for the two-person verification pass. **Not fixed in code** — changing a
national limit is reserved for the verified-check workflow, and it would move
golden-fixture expected verdicts.

## Roof assembly U-factor (clause 4.3.1), Composite zone

| Tier | Our schema (`envelope.json`) | HECBC 2022 / ECBC 2017 Table 4-4/4-5/4-6 |
|---|---|---|
| ECBC | 0.33 | 0.33  ✓ match |
| ECBC+ | 0.28 | 0.20 (Hospitality/Healthcare/Assembly) or 0.26 (Business/Educational/Shopping) |
| Super ECBC | 0.26 | 0.20 (all building types) |

Our single `all_zones` value of ECBC+ **0.28** and Super ECBC **0.26** does not
appear in the source tables. The source splits ECBC+ by building type
(0.20 / 0.26) and sets Super ECBC to a flat **0.20**.

Source read directly: HECBC 2022, Tables 4-4, 4-5, 4-6 (roof assembly U-factor),
pp. around the §4.3.1 roof section. Document:
https://cdnbbsr.s3waas.gov.in/s3f80ff32e08a25270b5f252ce39522f72/uploads/2023/08/202308221565273768.pdf

## Cross-checks that DID match (so the schema is not broadly wrong)

- Wall U-factor (4.3.2) Composite: ECBC 0.40 / ECBC+ 0.34 / Super 0.22 —
  matches `envelope.json` exactly.
- Roof ECBC tier 0.33 — matches.

## Action for the verifiers (Harshit + Mithielesh)

1. Open ECBC 2017 (BEE) Table 4-4/4-5/4-6 and confirm the roof ECBC+/Super
   values.
2. Decide whether the schema should carry building-type-split ECBC+ roof values
   (the checker currently uses one value per tier per zone — this may need a
   building-type dimension, or a documented conservative choice of the tightest
   value).
3. Re-derive the golden-fixture roof verdicts by hand before changing the value.
4. Only then flip `verified` via `entropy verify-schema`.

Until then the roof ECBC+/Super values remain `verified:false` and every report
carries the DRAFT banner, which is exactly the intended behaviour.
