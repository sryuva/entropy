# Entropy

**Draft ECBC compliance checks from building inputs, with every verdict tied to a clause.**

Entropy is a small MVP for India's Energy Conservation Building Code
(ECBC 2017). A manually filled building JSON goes in; a clause-by-clause
draft compliance report comes out. Missing values are shown as `NEEDS_DATA`
instead of being guessed.

This is not a permit submission package and it is not an engineer stamp. It is
the deterministic checking layer that can support a licensed engineer's review.

## MVP Scope

Included:

- Manual JSON intake for one building at a time
- ECBC 2017 envelope checks
- ECBC 2017 building-area lighting LPD check
- Gap file flow for missing inputs, with source/provenance required
- Text and browser-openable HTML draft reports
- Basic physical validation for input values

Deliberately out of scope for this MVP:

- EnergyPlus simulation
- IFC/DXF/DWG/PDF ingestion
- Cost database
- Electrical, renewable, HVAC, and state-amendment automation
- Engineer stamp workflow
- Excel/PDF export
- 3D model viewer

## Quick Start

```bash
pip install -e ".[dev]"
pytest

python -m engine.cli check examples/sample_building.json --html out/report.html
```

Generate a blank intake template:

```bash
python -m engine.cli template --out examples/my_building.json
```

Find missing values:

```bash
python -m engine.cli gaps examples/my_building.json --out examples/my_building.gaps.json
```

Fill each gap with both `value` and `source`, then rerun:

```bash
python -m engine.cli check examples/my_building.json \
  --resolutions examples/my_building.gaps.json \
  --out out/report.txt \
  --html out/report.html
```

## Layout

```text
schema/ecbc/          ECBC 2017 envelope + lighting rule data
engine/check/         deterministic clause checkers
engine/ingest/        gap/resolution flow
engine/report/        text + HTML report renderers
engine/cli.py         MVP commands
examples/             sample building JSON
tests/test_mvp.py     focused MVP tests
```

## Demo Story

Use `examples/sample_building.json` to show a mostly passing office.
Use `examples/skyline_one.json` to show a lighting-power deviation. Remove a
value, run `gaps`, fill the source-backed resolution, and regenerate the report.

The point of the MVP is simple: deterministic pass/fail/needs-data verdicts
with clause citations, no hidden guessing.
