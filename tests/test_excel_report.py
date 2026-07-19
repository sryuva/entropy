"""Content contract for the Excel deliverable.

Checks the report carries what trust requires: every clause citation, an
explicit MISSING marker, the DRAFT banner while any schema value is
unverified, and the reviewer block. No verdict expectations live here -
those belong to the golden fixtures.
"""
import json
from pathlib import Path

from openpyxl import load_workbook

from engine.check.envelope import check_envelope
from engine.check.lighting import check_lighting
from engine.models import Building
from engine.report.excel import render_excel

FIXTURE = Path(__file__).resolve().parent.parent / "examples" / "sample_building.json"


def _render(tmp_path: Path) -> list[str]:
    building = Building(**json.loads(FIXTURE.read_text()))
    checks = check_envelope(building) + check_lighting(building)
    out = render_excel(building, checks, tmp_path / "report.xlsx",
                       reviewer="T. Reviewer", licence_no="LIC-123")
    ws = load_workbook(out)["Compliance Check"]
    return [str(c.value) for row in ws.iter_rows() for c in row
            if c.value is not None]


def test_excel_content_contract(tmp_path):
    cells = _render(tmp_path)
    text = "\n".join(cells)

    # every clause is cited
    building = Building(**json.loads(FIXTURE.read_text()))
    for chk in check_envelope(building) + check_lighting(building):
        assert chk.clause_ref in cells

    # missing data is explicit, never blank
    assert "MISSING" in cells                       # srr_percent absent
    assert "NEEDS_DATA" in cells

    # draft banner while any schema value is unverified
    assert "DRAFT. NOT FOR SUBMISSION." in text

    # reviewer block
    assert "T. Reviewer" in cells
    assert "LIC-123" in cells
    assert "Revision log" in cells
