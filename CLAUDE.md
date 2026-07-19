# Entropy — Agent Instructions

Entropy is an ECBC 2017 (India building energy code) compliance pipeline:
drawings in → EnergyPlus simulation → clause-by-clause check → licensed
engineer sign-off → permit-ready report in 48 hours. We sell the finished,
stamped compliance package to developers — not software.

Read `docs/PLAN.md` for the full build plan and current sprint before
starting any task.

## Hard rules (never break these)

1. **No LLM in the verdict path.** Pass/fail per clause is computed by
   deterministic code in `engine/check/` against `schema/`. AI is only for
   input extraction and report prose. Never add an LLM call that decides,
   adjusts, or "sanity-checks" a compliance verdict.
2. **All compliance numbers live in `schema/`, never in Python.** If a check
   needs a new limit, it goes in the JSON schema with `clause`, `table`,
   and `verified: false`. Code reads schema; code never contains ECBC values.
3. **Missing input = `NEEDS_DATA`, never a default.** A value we don't have
   must surface in the report, not be guessed. `tests/test_golden.py`
   enforces this — keep it that way.
4. **`verified: false` stays until two humans check the value against the
   official ECBC 2017 BEE publication.** Only a human flips it, one commit
   per clause, commit message naming both verifiers. Never flip it yourself.
5. **Golden fixtures gate everything.** If you change checker behavior,
   expected verdicts in `tests/test_golden.py` may only change after a human
   re-derives them by hand. Run `pytest` before every commit.
6. **Client confidentiality.** Never commit client drawings, IFC/DWG files,
   models, or outputs — `.gitignore` blocks them; don't work around it.
   No client names in code, comments, or fixtures.
7. **Report tone.** Deliverables look like they come from a 20-year-old
   engineering consultancy: Inter/system fonts, dark green #0D2E36, plain
   tables, clause citations. No emoji, no gradients, no "AI-powered"
   anywhere on a report. No em-dashes in report prose.

## Conventions

- Python ≥3.11, pydantic v2 models in `engine/models.py`.
- Small, single-purpose commits with plain-language messages — commit
  velocity is part of our YC traction story.
- `pip install -e ".[dev]"` then `pytest` (must be green before push).
- CLI smoke test: `python -m engine.cli check examples/sample_building.json`.
- EnergyPlus lane uses eppy (`.[simulate]` extra); IFC ingestion uses
  IfcOpenShell (`.[ingest]` extra). Don't hand-roll IFC or IDF parsing.

## Architecture map

```
schema/zones.json          39 cities → 5 climate zones (draft)
schema/ecbc/envelope.json  §4 clauses, 3 tiers (ECBC/ECBC+/SuperECBC)
schema/ecbc/lighting.json  §6 LPD limits, building area method (draft)
engine/ingest/             IFC/DWG/PDF → Building model   (Sprint 1)
engine/simulate/           eppy → EnergyPlus → EPI        (Sprint 1)
engine/check/              deterministic clause checkers   (live: §4 + §6)
engine/report/             text + Excel (--xlsx); PDF next (live)
tests/                     golden fixtures                 (live)
```

## Current priorities (Sprint 0, YC deadline July 27 2026)

1. §6 lighting schema (`schema/ecbc/lighting.json`) + `engine/check/lighting.py`
2. Excel report deliverable (openpyxl) matching the report-tone rules
3. Run the pipeline on one real building (drawings arriving via Harshit)
4. Humans: verify §4 schema values against the ECBC 2017 PDF
