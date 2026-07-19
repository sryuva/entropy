# India MEP cost database

Target: 100,000+ SKUs of India-specific MEP components with regional pricing.

## Data discipline

Every record carries a `price_status` field:
- `simulated` - structurally-valid placeholder generated for pipeline
  development. NEVER used in a client deliverable.
- `quoted` - from a supplier quotation (source + date required)
- `verified` - cross-checked against 2+ sources within 90 days

The report layer refuses to include any `simulated` price. Harshit owns
replacing simulated seeds with quoted/verified data.

## Layout
- `schema.json` - record shape + category tree
- `seed/` - generated simulated seeds (gitignored except a small sample)
- `generate_seed.py` - deterministic seed generator (seeded RNG)
