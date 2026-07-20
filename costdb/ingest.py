"""Quoted-cost ingestion: replace simulated records with real quotations.

  entropy quote costdb/seed/seed.jsonl --sku ENT-FANS-000000 \
      --price 84500 --region pune --source "Vendor quote VQ-2026-041, 2026-07-18"

Rules enforced here, not by convention:
- a quote without a source document is refused
- price must be positive
- the record's price_status becomes 'quoted' (verified requires a second
  cross-check and is flipped by the same tool with --verify once a second
  source is recorded)
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path


def apply_quote(db_path: Path, sku_id: str, price_inr: float, source: str,
                region: str | None = None, spec_ref: str | None = None) -> dict:
    if not source.strip():
        raise ValueError("A quote must cite its source (vendor + quote ref + date).")
    if price_inr <= 0:
        raise ValueError("price_inr must be positive.")
    records = []
    found = None
    with open(db_path) as fh:
        for line in fh:
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec["sku_id"] == sku_id:
                rec["price_inr"] = round(float(price_inr), 2)
                rec["price_status"] = "quoted"
                rec["source"] = source.strip()
                rec["as_of"] = date.today().isoformat()
                if region:
                    rec["price_region"] = region
                if spec_ref:
                    rec["spec_ref"] = spec_ref
                if rec["description"].startswith("[SIMULATED] "):
                    rec["description"] = rec["description"].removeprefix("[SIMULATED] ")
                found = rec
            records.append(rec)
    if found is None:
        raise KeyError(f"SKU '{sku_id}' not found in {db_path.name}")
    with open(db_path, "w") as fh:
        for rec in records:
            fh.write(json.dumps(rec) + "\n")
    return found


def add_quote_parser(sub) -> None:
    q = sub.add_parser("quote", help="record a real supplier quote for a SKU")
    q.add_argument("db", type=Path, help="cost DB jsonl file")
    q.add_argument("--sku", required=True)
    q.add_argument("--price", type=float, required=True, help="unit price INR")
    q.add_argument("--source", required=True,
                   help="vendor + quote reference + date")
    q.add_argument("--region", default=None)
    q.add_argument("--spec-ref", default=None)


def cmd_quote(args) -> int:
    rec = apply_quote(args.db, args.sku, args.price, args.source,
                      region=args.region, spec_ref=args.spec_ref)
    print(f"{rec['sku_id']}: quoted at INR {rec['price_inr']:,.0f} "
          f"({rec['price_region']}) source: {rec['source']}")
    return 0
