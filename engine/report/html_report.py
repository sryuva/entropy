"""HTML rendering of the same PipelineResult that full_report.py prints.

Single source of truth: this module reads the identical objects and MUST NOT
introduce data of its own. Anything not in the result does not appear here.
Design intent: something you can open in a browser during a pilot
conversation - honest first, presentable second.
"""
from __future__ import annotations

import html
from datetime import date

from engine.models import Verdict
from engine.pipeline import PipelineResult

_CSS = """
:root{--ink:#0D2E36;--mut:#5C7276;--faint:#93A6A8;--hair:#E5ECEC;--bg:#F7FAF9;
--ok:#1E9E6E;--okbg:#E4F5EC;--warn:#B8892A;--warnbg:#FAF3DF;--bad:#C0564A;--badbg:#FBEDEB}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:Inter,-apple-system,"Segoe UI",sans-serif;background:var(--bg);
color:var(--ink);padding:48px 32px;line-height:1.5}
.wrap{max-width:1080px;margin:0 auto}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
header{border-bottom:2px solid var(--ink);padding-bottom:20px;margin-bottom:28px}
h1{font-size:24px;font-weight:600;letter-spacing:-.4px}
.meta{margin-top:8px;font-size:13.5px;color:var(--mut)}
.banner{border-radius:12px;padding:16px 20px;margin:24px 0;font-size:14px}
.banner.draft{background:var(--warnbg);border:1px solid rgba(184,137,42,.4);color:var(--warn)}
.banner.ok{background:var(--okbg);border:1px solid rgba(30,158,110,.35);color:var(--ok)}
h2{font-size:12px;letter-spacing:1.6px;color:var(--faint);margin:32px 0 12px;
font-family:ui-monospace,Menlo,monospace;text-transform:uppercase}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--hair);
border-radius:12px;overflow:hidden}
th{font-size:10.5px;letter-spacing:1.2px;color:var(--faint);text-align:left;
padding:12px 14px;border-bottom:1px solid var(--hair);font-weight:500;
font-family:ui-monospace,Menlo,monospace}
td{padding:11px 14px;font-size:13.5px;border-top:1px solid var(--hair)}
td.num,th.num{text-align:right;font-family:ui-monospace,Menlo,monospace;font-size:12.5px}
.chip{display:inline-block;min-width:34px;text-align:center;padding:3px 9px;
border-radius:6px;font-size:11px;font-weight:600;font-family:ui-monospace,Menlo,monospace}
.PASS{background:var(--okbg);color:var(--ok)}
.FAIL{background:var(--badbg);color:var(--bad)}
.NEEDS_DATA{background:var(--warnbg);color:var(--warn)}
.NA{background:#EFF3F3;color:var(--faint)}
.card{background:#fff;border:1px solid var(--hair);border-radius:12px;padding:18px 20px;font-size:13.5px}
.card p{margin-bottom:6px}
.big{font-size:26px;font-weight:600;letter-spacing:-.6px}
.small{font-size:12px;color:var(--mut)}
.unver{font-size:10.5px;color:var(--warn);font-family:ui-monospace,Menlo,monospace}
footer{margin-top:40px;padding-top:18px;border-top:1px solid var(--hair);
font-size:11.5px;color:var(--faint)}
"""


def _esc(v) -> str:
    return html.escape(str(v))


def render_html(res: PipelineResult) -> str:
    b = res.building
    zone = next((c[0].zone for c in res.checks.values() if c), b.zone or "?")
    n = {"PASS": 0, "FAIL": 0, "NEEDS_DATA": 0}
    unverified = False
    body: list[str] = []

    for chapter, checks in res.checks.items():
        rows = []
        for c in checks:
            unverified |= not c.schema_verified
            if c.verdict.value in n:
                n[c.verdict.value] += 1
            cls = c.verdict.name if c.verdict is not Verdict.NOT_APPLICABLE else "NA"
            limit = f"{c.limit:g} {_esc(c.unit)}" if c.limit is not None else "-"
            actual = f"{c.actual:g}" if c.actual is not None else "missing"
            flag = "" if c.schema_verified else \
                '<div class="unver">value pending 2-person verification</div>'
            rows.append(
                f"<tr><td class='mono'>{_esc(c.clause_ref)}</td>"
                f"<td>{_esc(c.description)}{flag}</td>"
                f"<td class='num'>{limit}</td><td class='num'>{actual}</td>"
                f"<td class='num'><span class='chip {cls}'>{_esc(c.verdict.value)}</span></td></tr>")
        body.append(
            f"<h2>{_esc(chapter)}</h2><table><tr><th>CLAUSE</th><th>REQUIREMENT</th>"
            f"<th class='num'>LIMIT</th><th class='num'>MEASURED</th>"
            f"<th class='num'>STATUS</th></tr>{''.join(rows)}</table>")

    # simulation
    if res.simulation:
        s = res.simulation
        ca = s["conversion_assumptions"]
        san = s.get("sanity", {})
        sline = (f"Sanity: within the plausible {san.get('typology')} range "
                 f"{san.get('band')} kWh/m2.yr." if san.get("status") == "in_band"
                 else f"Sanity: {_esc(san.get('status', 'unchecked'))} "
                      f"{_esc(san.get('note', ''))}")
        sim = (f"<div class='card'><div class='big'>{s['epi_kwh_m2_yr']} "
               f"<span class='small'>kWh/m2.yr</span></div>"
               f"<p class='small'>Annual EnergyPlus run, {s['hours']} hours, "
               f"weather {_esc(s['weather_file'])}</p>"
               f"<p class='small'>Model: {_esc(s.get('model', 'single-zone'))} "
               f"ideal-loads. Declared: cooling COP {ca['cooling_cop']}, heating "
               f"efficiency {ca['heating_efficiency']}.</p>"
               f"<p class='small'>{sline}</p></div>")
    else:
        sim = f"<div class='card'><b>NOT RUN.</b> {_esc(res.simulation_note)}</div>"
    body.append(f"<h2>whole-building simulation</h2>{sim}")

    # cost
    if res.cost:
        rows = []
        for l in res.cost.lines:
            up = f"{l.unit_price_inr:,.0f}" if l.unit_price_inr is not None \
                else "<span class='chip NEEDS_DATA'>WITHHELD</span>"
            lt = f"{l.line_total_inr:,.0f}" if l.line_total_inr is not None else "-"
            rows.append(f"<tr><td class='mono'>{_esc(l.sku_id)}</td>"
                        f"<td>{_esc(l.description)}</td><td class='num'>{l.qty:g}</td>"
                        f"<td class='num'>{up}</td><td class='num'>{lt}</td>"
                        f"<td>{_esc(l.price_status)}</td></tr>")
        note = ("" if res.cost.complete else
                f"<p class='small' style='margin-top:10px'>{res.cost.withheld_lines} "
                "line(s) withheld pending quoted pricing. This estimate is INCOMPLETE.</p>")
        body.append(
            f"<h2>cost estimate</h2><table><tr><th>SKU</th><th>DESCRIPTION</th>"
            f"<th class='num'>QTY</th><th class='num'>UNIT</th><th class='num'>TOTAL</th>"
            f"<th>STATUS</th></tr>{''.join(rows)}"
            f"<tr><td colspan='4'><b>Total (priced lines only)</b></td>"
            f"<td class='num'><b>{res.cost.total_inr:,.0f}</b></td><td>INR</td></tr>"
            f"</table>{note}")

    if res.resolution_notes:
        items = "".join(f"<p>{_esc(x)}</p>" for x in res.resolution_notes)
        body.append(f"<h2>human-supplied data</h2><div class='card'>{items}</div>")

    stamp = res.review.stamp_block() if res.review else "No review record."
    events = "".join(
        f"<p class='small mono'>{_esc(e.at)} &nbsp; {_esc(e.from_state)} &rarr; "
        f"{_esc(e.to_state)} &nbsp; by {_esc(e.actor)}"
        + (f" ({_esc(e.note)})" if e.note else "") + "</p>"
        for e in (res.review.events if res.review else []))
    body.append(f"<h2>engineer sign-off</h2><div class='card'><p>{_esc(stamp)}</p>{events}</div>")

    reasons = []
    if unverified:
        reasons.append("schema values pending 2-person verification")
    if n["NEEDS_DATA"]:
        reasons.append(f"{n['NEEDS_DATA']} clause(s) awaiting data")
    if res.cost and not res.cost.complete:
        reasons.append("cost lines awaiting quoted pricing")
    banner = (f"<div class='banner draft'><b>DRAFT - NOT FOR SUBMISSION.</b> "
              f"{_esc('; '.join(reasons))}.</div>" if reasons else
              "<div class='banner ok'><b>Verified.</b> All schema values "
              "2-person verified, no missing data, pricing complete.</div>")

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Entropy compliance report - {_esc(b.name)}</title><style>{_CSS}</style></head>
<body><div class="wrap"><header>
<h1>ECBC 2017 compliance report</h1>
<div class="meta">{_esc(b.name)} &nbsp;|&nbsp; {_esc(b.city.title() or 'location not supplied')}
&nbsp;|&nbsp; Climate zone: {_esc(zone)} &nbsp;|&nbsp; Target: {_esc(b.compliance_level.value.upper())}
&nbsp;|&nbsp; {date.today().isoformat()}</div></header>
{banner}
<div class="card"><b>{n['PASS']} pass &nbsp; {n['FAIL']} deviation(s) &nbsp;
{n['NEEDS_DATA']} awaiting data</b></div>
{''.join(body)}
<footer>Generated by Entropy. Every verdict cites its ECBC clause; missing inputs are
reported, never guessed; simulated prices are withheld from deliverables. This report
supports, and does not replace, review and sign-off by a licensed engineer.</footer>
</div></body></html>"""
