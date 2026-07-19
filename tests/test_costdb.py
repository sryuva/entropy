import json

import pytest

from costdb.estimate import estimate


def _write_db(tmp_path, records):
    p = tmp_path / "db.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in records))
    return p


def _write_boq(tmp_path, items):
    p = tmp_path / "boq.json"
    p.write_text(json.dumps({"items": items}))
    return p


BASE = {"category": "hvac.fans", "description": "fan", "unit": "no",
        "spec_ref": "", "price_region": "ncr", "as_of": "2026-07-19"}


def test_simulated_price_is_withheld_and_excluded(tmp_path):
    db = _write_db(tmp_path, [
        {**BASE, "sku_id": "S1", "price_inr": 1000, "price_status": "simulated", "source": ""},
        {**BASE, "sku_id": "Q1", "price_inr": 2000, "price_status": "quoted",
         "source": "Vendor quote VQ-11, 2026-07-01"},
    ])
    boq = _write_boq(tmp_path, [{"sku_id": "S1", "qty": 3}, {"sku_id": "Q1", "qty": 2}])
    est = estimate(boq, db)
    sim = next(l for l in est.lines if l.sku_id == "S1")
    assert sim.unit_price_inr is None and sim.line_total_inr is None
    assert est.total_inr == 4000.0
    assert est.withheld_lines == 1 and not est.complete


def test_unknown_sku_fails_loudly(tmp_path):
    db = _write_db(tmp_path, [{**BASE, "sku_id": "Q1", "price_inr": 1,
                               "price_status": "quoted", "source": "q"}])
    boq = _write_boq(tmp_path, [{"sku_id": "NOPE", "qty": 1}])
    with pytest.raises(KeyError, match="unknown SKU"):
        estimate(boq, db)
