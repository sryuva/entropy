# Entropy

**Permit-ready MEP compliance in 48 hours, not 6 weeks.**

Entropy is an AI-assisted compliance pipeline for India's Energy Conservation
Building Code (ECBC 2017). Drawings and building data go in; a clause-by-clause
compliance report comes out — reviewed and stamped by a licensed engineer.

## Design principles

1. **Deterministic verdicts.** Pass/fail per clause is computed by code against
   the machine-readable ECBC schema — never by an LLM. AI is used only for
   input extraction and report drafting.
2. **Every verdict cites its clause.** Each check line carries the ECBC 2017
   clause and table reference so any engineer can audit it against the
   printed code.
3. **Golden fixtures.** Reference buildings with hand-calculated expected
   results gate every change (`pytest`).
4. **Engineer in the loop.** Every report carries the reviewing engineer's
   name, licence number, and revision log. The stamp is the product.

## Layout

```
schema/    machine-readable ECBC 2017 (the core asset)
engine/    ingest -> simulate (EnergyPlus/eppy) -> check -> report
tests/     golden fixtures
examples/  sample building inputs
```

## Quick start

```bash
pip install -e ".[dev]"
pytest
python -m engine.cli check examples/sample_building.json --zone composite
```

## Status

Sprint 0. Envelope (§4) checks live; HVAC (§5) and lighting (§6) next.
Schema values are drafted from ECBC 2017 and flagged `"verified": false`
until independently verified against the official BEE publication by two
team members. Do not deliver a client report from unverified values.
