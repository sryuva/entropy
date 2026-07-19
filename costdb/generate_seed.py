"""Deterministic simulated-seed generator for the cost DB.

Generates structurally-realistic records so the pipeline, dedupe, and report
integration can be built and tested BEFORE real quotations arrive. All output
is price_status="simulated" and is refused by the report layer.

Usage: python costdb/generate_seed.py --count 5000 --out costdb/seed/seed.jsonl
"""
from __future__ import annotations

import argparse
import json
import random
from datetime import date
from pathlib import Path

SCHEMA = json.loads((Path(__file__).parent / "schema.json").read_text())
REGIONS = ["ncr", "mumbai", "bengaluru", "hyderabad", "pune", "chennai"]
UNITS = {"hvac": ["no", "m", "m2", "set"], "electrical": ["no", "m", "set"],
         "plumbing": ["no", "m", "set"], "fire": ["no", "m", "set"]}
BANDS = {  # plausible INR magnitude bands per top-level category (simulated!)
    "hvac": (800, 4_500_000), "electrical": (150, 2_500_000),
    "plumbing": (90, 900_000), "fire": (250, 1_800_000),
}


def generate(count: int, seed: int = 2026) -> list[dict]:
    rng = random.Random(seed)
    cats = SCHEMA["categories"]
    out = []
    for i in range(count):
        cat = rng.choice(cats)
        top = cat.split(".")[0]
        lo, hi = BANDS[top]
        out.append({
            "sku_id": f"ENT-{cat.split('.')[1][:4].upper()}-{i:06d}",
            "category": cat,
            "description": f"[SIMULATED] {cat} component variant {i % 97}",
            "unit": rng.choice(UNITS[top]),
            "spec_ref": "",
            "price_inr": round(rng.uniform(lo, hi), -1),
            "price_region": rng.choice(REGIONS),
            "price_status": "simulated",
            "source": "",
            "as_of": date.today().isoformat(),
        })
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=5000)
    ap.add_argument("--out", type=Path,
                    default=Path(__file__).parent / "seed" / "seed.jsonl")
    args = ap.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w") as fh:
        for rec in generate(args.count):
            fh.write(json.dumps(rec) + "\n")
    print(f"wrote {args.count} simulated records to {args.out}")
