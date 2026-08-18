"""MVP report renderers.

The MVP has one source of truth: a Building plus deterministic ClauseCheck
objects. Text and HTML render the same checks, cite every clause, show
NEEDS_DATA instead of guessing, and always label unverified schema values as
draft.
"""
from __future__ import annotations

import html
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


def _esc(value) -> str:
    return html.escape(str(value))


def render_html(building: Building, checks: list[ClauseCheck],
                reviewer: str = "UNASSIGNED", licence_no: str = "-") -> str:
    zone = checks[0].zone if checks else (building.zone or "?")
    n_pass = sum(1 for c in checks if c.verdict is Verdict.PASS)
    n_fail = sum(1 for c in checks if c.verdict is Verdict.FAIL)
    n_data = sum(1 for c in checks if c.verdict is Verdict.NEEDS_DATA)
    unverified = any(not c.schema_verified for c in checks)

    rows = []
    for c in checks:
        limit = f"{c.limit:g} {_esc(c.unit)}" if c.limit is not None else "-"
        actual = f"{c.actual:g}" if c.actual is not None else "missing"
        schema = "verified" if c.schema_verified else "pending verification"
        rows.append(
            "<tr>"
            f"<td>{_esc(c.clause_ref)}</td>"
            f"<td>{_esc(c.description)}</td>"
            f"<td>{_esc(c.table_ref or '-')}</td>"
            f"<td class='num'>{limit}</td>"
            f"<td class='num'>{actual}</td>"
            f"<td><span class='pill {c.verdict.name}'>{_esc(c.verdict.value)}</span></td>"
            f"<td>{schema}</td>"
            "</tr>"
        )

    reasons = []
    if unverified:
        reasons.append("schema values pending 2-person verification")
    if n_data:
        reasons.append(f"{n_data} input(s) still missing")
    banner = ""
    if reasons:
        banner = (
            "<section class='banner'>"
            "<strong>DRAFT - NOT FOR SUBMISSION.</strong> "
            f"{_esc('; '.join(reasons))}."
            "</section>"
        )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Entropy ECBC draft - {_esc(building.name)}</title>
<style>
:root {{ --ink:#173238; --muted:#60767a; --line:#dbe5e5; --bg:#f7faf9;
--ok:#1b7f5f; --bad:#b23b3b; --warn:#9a6a17; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; padding:32px; font-family:Inter,Segoe UI,Arial,sans-serif;
background:var(--bg); color:var(--ink); line-height:1.45; }}
main {{ max-width:1080px; margin:0 auto; }}
header {{ border-bottom:2px solid var(--ink); padding-bottom:16px; margin-bottom:20px; }}
h1 {{ margin:0 0 6px; font-size:24px; }}
.meta, footer {{ color:var(--muted); font-size:13px; }}
.summary {{ margin:18px 0; font-weight:600; }}
.banner {{ margin:18px 0; padding:14px 16px; border:1px solid #e2c46d;
background:#fff7df; color:var(--warn); }}
table {{ width:100%; border-collapse:collapse; background:white; border:1px solid var(--line); }}
th, td {{ padding:10px 12px; border-top:1px solid var(--line); text-align:left; font-size:13px; }}
th {{ color:var(--muted); font-size:11px; text-transform:uppercase; letter-spacing:.04em; }}
.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
.pill {{ display:inline-block; min-width:72px; text-align:center; padding:3px 8px; border-radius:4px; font-weight:700; font-size:11px; }}
.PASS {{ color:var(--ok); background:#e5f4ee; }}
.FAIL {{ color:var(--bad); background:#f8e9e9; }}
.NEEDS_DATA {{ color:var(--warn); background:#fff1c7; }}
.NOT_APPLICABLE {{ color:var(--muted); background:#eef3f3; }}
footer {{ margin-top:24px; border-top:1px solid var(--line); padding-top:14px; }}
</style>
</head>
<body>
<main>
<header>
<h1>ECBC 2017 Draft Compliance Check</h1>
<div class="meta">{_esc(building.name)} | {_esc(building.city.title())} |
Climate zone: {_esc(zone)} | Target: {_esc(building.compliance_level.value.upper())} |
{date.today().isoformat()}</div>
</header>
{banner}
<div class="summary">{n_pass} pass, {n_fail} deviation(s), {n_data} awaiting data</div>
<table>
<thead><tr><th>Clause</th><th>Requirement</th><th>Table</th><th class="num">Limit</th><th class="num">Actual</th><th>Status</th><th>Schema</th></tr></thead>
<tbody>{''.join(rows)}</tbody>
</table>
<footer>
Reviewer: {_esc(reviewer)} | Licence no: {_esc(licence_no)}<br>
This draft supports, and does not replace, review and sign-off by a licensed engineer.
</footer>
</main>
</body>
</html>"""
