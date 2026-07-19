"""Report renderer v0: plain-text compliance summary.

v1 will add the Excel deliverable (openpyxl) and branded PDF. The content
contract is fixed here: clause citation on every line, explicit NEEDS_DATA,
reviewer block, and the unverified-schema banner whenever any clause value
has not passed 2-person verification.
"""
from __future__ import annotations

from datetime import date

from engine.models import Building, ClauseCheck, Verdict


def render_text(building: Building, checks: list[ClauseCheck],
                reviewer: str = "UNASSIGNED", licence_no: str = "-") -> str:
    zone = checks[0].zone if checks else (building.zone or "?")
    n_pass = sum(1 for c in checks if c.verdict is Verdict.PASS)
    n_fail = sum(1 for c in checks if c.verdict is Verdict.FAIL)
    n_data = sum(1 for c in checks if c.verdict is Verdict.NEEDS_DATA)
    unverified = any(not c.schema_verified for c in checks)

    lines = [
        "ENTROPY - ECBC 2017 COMPLIANCE CHECK (Prescriptive: Envelope + Lighting)",
        f"Project: {building.name}",
        f"Location: {building.city.title()}  |  Climate zone: {zone}  |  "
        f"Target level: {building.compliance_level.value.upper()}",
        f"Date: {date.today().isoformat()}",
        "-" * 118,
    ]
    lines += [c.line() for c in checks]
    lines += [
        "-" * 118,
        f"Result: {n_pass} pass, {n_fail} deviation(s), {n_data} awaiting data "
        f"of {len(checks)} checks",
    ]
    if unverified:
        lines += [
            "",
            "*** DRAFT - NOT FOR SUBMISSION ***",
            "One or more schema values are pending 2-person verification "
            "against the official ECBC 2017 publication.",
        ]
    lines += [
        "",
        f"Reviewing engineer: {reviewer}   Licence no: {licence_no}",
        "This report supports, and does not replace, review and sign-off by a "
        "licensed engineer.",
    ]
    return "\n".join(lines)
