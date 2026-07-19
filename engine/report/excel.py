"""Excel deliverable (openpyxl).

Same content contract as the text report: clause citation on every line,
explicit NEEDS_DATA, reviewer block, revision log, and a DRAFT banner
whenever any schema value has not passed 2-person verification. Styling per
report-tone rules: Inter, dark green #0D2E36, plain bordered tables. No
colour-coded verdicts, no fills beyond the header row.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from engine.models import Building, ClauseCheck, Verdict

BRAND_GREEN = "0D2E36"
FONT = "Inter"

_thin = Side(style="thin", color="B0B0B0")
_box = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)

COLUMNS = [
    ("Clause", 16), ("Table", 11), ("Requirement", 52), ("Unit", 9),
    ("Limit", 9), ("Actual", 9), ("Verdict", 12), ("Schema status", 22),
]


def _cell(ws, row: int, col: int, value, *, bold=False, size=10,
          color="000000", fill=None, wrap=False):
    c = ws.cell(row=row, column=col, value=value)
    c.font = Font(name=FONT, size=size, bold=bold, color=color)
    c.alignment = Alignment(vertical="center", wrap_text=wrap)
    if fill:
        c.fill = PatternFill("solid", fgColor=fill)
    return c


def render_excel(building: Building, checks: list[ClauseCheck],
                 out_path: str | Path,
                 reviewer: str = "UNASSIGNED", licence_no: str = "-") -> Path:
    out_path = Path(out_path)
    zone = checks[0].zone if checks else (building.zone or "?")
    n_pass = sum(1 for c in checks if c.verdict is Verdict.PASS)
    n_fail = sum(1 for c in checks if c.verdict is Verdict.FAIL)
    n_data = sum(1 for c in checks if c.verdict is Verdict.NEEDS_DATA)
    unverified = any(not c.schema_verified for c in checks)

    wb = Workbook()
    ws = wb.active
    ws.title = "Compliance Check"
    ws.sheet_view.showGridLines = False

    for i, (_, width) in enumerate(COLUMNS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width

    _cell(ws, 1, 1, "ENTROPY", bold=True, size=16, color=BRAND_GREEN)
    _cell(ws, 2, 1, "ECBC 2017 Compliance Check (Prescriptive: Envelope + Lighting)",
          bold=True, size=11)

    row = 4
    meta = [
        ("Project", building.name),
        ("Location", building.city.title()),
        ("Climate zone", zone),
        ("Target level", building.compliance_level.value.upper()),
        ("Building type", building.building_type or "NOT PROVIDED"),
        ("Date", date.today().isoformat()),
    ]
    for label, value in meta:
        _cell(ws, row, 1, label, bold=True)
        _cell(ws, row, 2, value)
        row += 1

    if unverified:
        row += 1
        c = _cell(ws, row, 1,
                  "DRAFT. NOT FOR SUBMISSION. One or more code limits below are "
                  "pending 2-person verification against the official ECBC 2017 "
                  "publication (BEE).",
                  bold=True, color="FFFFFF", fill=BRAND_GREEN, wrap=True)
        ws.merge_cells(start_row=row, start_column=1,
                       end_row=row, end_column=len(COLUMNS))
        ws.row_dimensions[row].height = 30
        row += 1

    row += 1
    header_row = row
    for i, (title, _) in enumerate(COLUMNS, start=1):
        c = _cell(ws, row, i, title, bold=True, color="FFFFFF", fill=BRAND_GREEN)
        c.border = _box
    row += 1

    for chk in checks:
        values = [
            chk.clause_ref,
            chk.table_ref or "-",
            chk.description,
            chk.unit,
            chk.limit if chk.limit is not None else "-",
            chk.actual if chk.actual is not None else "MISSING",
            chk.verdict.value,
            "verified" if chk.schema_verified else "pending verification",
        ]
        emphatic = chk.verdict in (Verdict.FAIL, Verdict.NEEDS_DATA)
        for i, v in enumerate(values, start=1):
            c = _cell(ws, row, i, v, wrap=(i == 3),
                      bold=(i == 7 and emphatic))
            c.border = _box
        row += 1

    row += 1
    _cell(ws, row, 1, "Result", bold=True)
    _cell(ws, row, 2,
          f"{n_pass} pass, {n_fail} deviation(s), {n_data} awaiting data "
          f"of {len(checks)} checks")
    row += 2

    _cell(ws, row, 1, "Reviewing engineer", bold=True)
    _cell(ws, row, 2, reviewer)
    row += 1
    _cell(ws, row, 1, "Licence no.", bold=True)
    _cell(ws, row, 2, licence_no)
    row += 1
    _cell(ws, row, 1,
          "This report supports, and does not replace, review and sign-off "
          "by a licensed engineer.")
    row += 2

    _cell(ws, row, 1, "Revision log", bold=True, color=BRAND_GREEN)
    row += 1
    for i, title in enumerate(["Rev", "Date", "Description", "By"], start=1):
        c = _cell(ws, row, i, title, bold=True, color="FFFFFF", fill=BRAND_GREEN)
        c.border = _box
    row += 1
    for i, v in enumerate(["0", date.today().isoformat(),
                           "Initial issue (pipeline output)", reviewer], start=1):
        c = _cell(ws, row, i, v)
        c.border = _box

    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
    wb.save(out_path)
    return out_path
