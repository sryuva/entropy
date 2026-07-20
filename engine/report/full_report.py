"""The deliverable: full compliance report from a PipelineResult.

Content contract (enforced, not aspirational):
- every clause verdict cites its ECBC clause reference
- NEEDS_DATA lines are printed, never hidden
- v0 simulation assumptions are printed whenever simulation ran
- cost lines with simulated prices show WITHHELD, totals cover priced lines only
- stamp block states PENDING unless a licensed engineer actually stamped
- DRAFT banner until every schema value used has 2-person verification
"""
from __future__ import annotations

from datetime import date

from engine.models import Verdict
from engine.pipeline import PipelineResult

W = 100


def render_full(res: PipelineResult) -> str:
    b = res.building
    zone = next((c[0].zone for c in res.checks.values() if c), b.zone or "?")
    lines: list[str] = []
    add = lines.append

    add("ENTROPY - ECBC 2017 COMPLIANCE REPORT")
    add(f"Project: {b.name}")
    add(f"Location: {b.city.title()}  |  Climate zone: {zone}  |  "
        f"Target: {b.compliance_level.value.upper()}")
    add(f"Date: {date.today().isoformat()}")
    add("=" * W)

    unverified = False
    n_pass = n_fail = n_data = 0
    for chapter, checks in res.checks.items():
        add("")
        add(f"-- {chapter.upper()} " + "-" * (W - len(chapter) - 4))
        for c in checks:
            add(c.line())
            unverified |= not c.schema_verified
            n_pass += c.verdict is Verdict.PASS
            n_fail += c.verdict is Verdict.FAIL
            n_data += c.verdict is Verdict.NEEDS_DATA

    add("")
    add(f"-- WHOLE-BUILDING SIMULATION " + "-" * (W - 29))
    if res.simulation:
        s = res.simulation
        add(f"EPI: {s['epi_kwh_m2_yr']} kWh/m2.yr  "
            f"(annual EnergyPlus run, {s['hours']} hours, "
            f"weather {s['weather_file']})")
        add(f"Electricity {s['electricity_kwh']} kWh | cooling elec-equiv "
            f"{s['cooling_electric_equiv_kwh']} kWh | heating elec-equiv "
            f"{s['heating_electric_equiv_kwh']} kWh")
        ca = s["conversion_assumptions"]
        model = s.get("model", "single-zone")
        add(f"Model: {model} ideal-loads. Declared assumptions: cooling COP "
            f"{ca['cooling_cop']}, heating efficiency {ca['heating_efficiency']}; "
            "see engine/simulate/idf_builder.py "
            + ("MULTIZONE_ASSUMPTIONS" if model == "multizone" else "V0_ASSUMPTIONS")
            + " for every modelling simplification.")
        san = s.get("sanity")
        if san:
            if san["status"] == "in_band":
                add(f"Sanity: EPI within the plausible {san['typology']} range "
                    f"{san['band']} kWh/m2.yr.")
            else:
                add(f"Sanity: {san['status']} - {san['note']}")
    else:
        add(f"NOT RUN: {res.simulation_note}")

    add("")
    add(f"-- COST ESTIMATE " + "-" * (W - 17))
    if res.cost:
        add(f"{'SKU':<18} {'DESCRIPTION':<38} {'QTY':>6} {'UNIT PRICE':>12} "
            f"{'TOTAL':>14}  STATUS")
        for l in res.cost.lines:
            up = f"{l.unit_price_inr:,.0f}" if l.unit_price_inr is not None else "WITHHELD"
            lt = f"{l.line_total_inr:,.0f}" if l.line_total_inr is not None else "-"
            add(f"{l.sku_id:<18} {l.description[:38]:<38} {l.qty:>6g} "
                f"{up:>12} {lt:>14}  {l.price_status}")
        add(f"{'TOTAL (priced lines only)':<64} "
            f"{res.cost.total_inr:>26,.0f} INR")
        if not res.cost.complete:
            add(f"NOTE: {res.cost.withheld_lines} line(s) withheld pending "
                "quoted/verified pricing. This estimate is INCOMPLETE.")
    else:
        add(res.cost_note)

    if res.resolution_notes:
        add("")
        add(f"-- HUMAN-SUPPLIED DATA " + "-" * (W - 23))
        for n in res.resolution_notes:
            add(f"  {n}")

    add("")
    add(f"-- RESULT " + "-" * (W - 10))
    add(f"{n_pass} pass, {n_fail} deviation(s), {n_data} awaiting data")
    add("")
    add(f"-- ENGINEER SIGN-OFF " + "-" * (W - 21))
    add(res.review.stamp_block() if res.review else "No review record.")
    if res.review:
        for e in res.review.events:
            add(f"  {e.at}  {e.from_state} -> {e.to_state}  by {e.actor}"
                + (f"  ({e.note})" if e.note else ""))

    if unverified or n_data or (res.cost and not res.cost.complete):
        add("")
        add("*" * W)
        add("DRAFT - NOT FOR SUBMISSION")
        reasons = []
        if unverified:
            reasons.append("schema values pending 2-person verification")
        if n_data:
            reasons.append(f"{n_data} clause(s) awaiting data")
        if res.cost and not res.cost.complete:
            reasons.append("cost lines awaiting quoted pricing")
        add("Reasons: " + "; ".join(reasons))
        add("*" * W)
    return "\n".join(lines)
