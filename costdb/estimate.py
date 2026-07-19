"""Cost estimation from a bill of quantities against the cost DB.

ENFORCEMENT: simulated prices never reach a deliverable. A BOQ line whose
SKU carries price_status="simulated" appears in the output with its price
WITHHELD and is excluded from totals. Totals are computed only over
quoted/verified records and say so.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

DELIVERABLE_STATUSES = {"quoted", "verified"}


@dataclass
class CostLine:
    sku_id: str
    description: str
    unit: str
    qty: float
    price_status: str
    unit_price_inr: float | None   # None = withheld (simulated)
    line_total_inr: float | None
    source: str


@dataclass
class CostEstimate:
    lines: list[CostLine]
    total_inr: float               # over deliverable lines only
    deliverable_lines: int
    withheld_lines: int

    @property
    def complete(self) -> bool:
        return self.withheld_lines == 0


def load_costdb(path: Path) -> dict[str, dict]:
    db = {}
    with open(path) as fh:
        for line in fh:
            if line.strip():
                rec = json.loads(line)
                db[rec["sku_id"]] = rec
    return db


def estimate(boq_path: Path, costdb_path: Path) -> CostEstimate:
    db = load_costdb(costdb_path)
    boq = json.loads(boq_path.read_text())
    lines: list[CostLine] = []
    total = 0.0
    withheld = 0
    for item in boq["items"]:
        sku = db.get(item["sku_id"])
        if sku is None:
            raise KeyError(f"BOQ references unknown SKU '{item['sku_id']}'")
        qty = float(item["qty"])
        if sku["price_status"] in DELIVERABLE_STATUSES:
            unit_price = float(sku["price_inr"])
            line_total = round(unit_price * qty, 2)
            total += line_total
        else:
            unit_price = None
            line_total = None
            withheld += 1
        lines.append(CostLine(
            sku_id=sku["sku_id"], description=sku["description"],
            unit=sku["unit"], qty=qty, price_status=sku["price_status"],
            unit_price_inr=unit_price, line_total_inr=line_total,
            source=sku.get("source", ""),
        ))
    return CostEstimate(lines=lines, total_inr=round(total, 2),
                        deliverable_lines=len(lines) - withheld,
                        withheld_lines=withheld)
