"""CLI.

  entropy check examples/sample_building.json          prescriptive checks only
  entropy gaps  examples/sample_building.json          write NEEDS_DATA gap file
  entropy run   examples/sample_building.json [opts]   full pipeline -> report
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from engine.check.envelope import check_envelope
from engine.models import Building
from engine.report.render import render_text


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="entropy")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="run prescriptive envelope checks")
    c.add_argument("building_json", type=Path)
    c.add_argument("--zone", default=None)
    c.add_argument("--reviewer", default="UNASSIGNED")
    c.add_argument("--licence", default="-")
    c.add_argument("--xlsx", type=Path, default=None,
                   help="also write the Excel deliverable to this path")

    g = sub.add_parser("gaps", help="write NEEDS_DATA gap file for a building")
    g.add_argument("building_json", type=Path)
    g.add_argument("--out", type=Path, default=None)

    r = sub.add_parser("run", help="full pipeline: ingest->check->simulate->cost->report")
    r.add_argument("building_file", type=Path)
    r.add_argument("--resolutions", type=Path, default=None)
    r.add_argument("--boq", type=Path, default=None)
    r.add_argument("--costdb", type=Path, default=None)
    r.add_argument("--state", default=None)
    r.add_argument("--area", type=float, default=1000.0,
                   help="conditioned floor area m2 (until IFC supplies it)")
    r.add_argument("--no-simulate", action="store_true")
    r.add_argument("--multizone", action="store_true",
                   help="perimeter/core multi-zone model instead of single zone")
    r.add_argument("--typology", default="office",
                   help="building typology for the EPI sanity band")
    r.add_argument("--review", type=Path, default=None,
                   help="review record JSON from the stamp workflow")
    r.add_argument("--workdir", type=Path, default=Path("out"))
    r.add_argument("--out", type=Path, default=None,
                   help="write report to file (default: workdir/report.txt)")
    r.add_argument("--html", type=Path, default=None,
                   help="also write an HTML report to this path")
    r.add_argument("--view", type=Path, default=None,
                   help="also write a 3D model viewer (requires an IFC input)")

    from engine.review.cli_review import add_review_parser, cmd_review
    add_review_parser(sub)
    from engine.verify_schema import add_verify_parser, cmd_verify
    add_verify_parser(sub)
    from costdb.ingest import add_quote_parser, cmd_quote
    add_quote_parser(sub)
    from engine.verify_status import add_verify_status_parser, cmd_verify_status
    add_verify_status_parser(sub)
    v = sub.add_parser("view", help="3D viewer of an ingested IFC model")
    v.add_argument("ifc_file", type=Path)
    v.add_argument("--out", type=Path, default=None)

    args = p.parse_args(argv)

    if args.cmd == "review":
        return cmd_review(args)
    if args.cmd == "verify-schema":
        return cmd_verify(args)
    if args.cmd == "quote":
        return cmd_quote(args)
    if args.cmd == "verify-status":
        return cmd_verify_status(args)
    if args.cmd == "view":
        from engine.viz.model3d import build_viewer
        out = args.out or args.ifc_file.with_suffix(".viewer.html")
        info = build_viewer(args.ifc_file, out, title=args.ifc_file.stem)
        print(f"3D viewer written to {out}")
        print(f"  {info['elements']} elements meshed"
              + (f", {info['skipped']} skipped" if info['skipped'] else ""))
        print(f"  disciplines: {info['counts']}")
        return 0

    if args.cmd == "check":
        data = json.loads(args.building_json.read_text())
        building = Building(**data)
        if args.zone:
            building.zone = args.zone
        checks = check_envelope(building)
        print(render_text(building, checks, reviewer=args.reviewer,
                          licence_no=args.licence))
        if args.xlsx:
            from engine.report.xlsx import render_xlsx
            render_xlsx(building, checks, args.xlsx,
                        reviewer=args.reviewer, licence_no=args.licence)
            print(f"\nExcel deliverable written to {args.xlsx}")
        return 0

    if args.cmd == "gaps":
        from engine.ingest.loader import load_building
        from engine.ingest.resolve import write_gap_file
        building = load_building(args.building_json)
        out = args.out or args.building_json.with_suffix(".gaps.json")
        n = write_gap_file(building, out)
        print(f"{n} gap(s) written to {out}")
        print("Fill 'value' AND 'source' for each, then:")
        print(f"  entropy run {args.building_json} --resolutions {out}")
        return 0

    if args.cmd == "run":
        from engine.pipeline import run_pipeline
        from engine.report.full_report import render_full
        res = run_pipeline(
            args.building_file, resolutions=args.resolutions, boq=args.boq,
            costdb_file=args.costdb, state=args.state,
            floor_area_m2=args.area, workdir=args.workdir,
            simulate=not args.no_simulate, multizone=args.multizone,
            typology=args.typology, review_file=args.review,
            progress=lambda m: print(m, flush=True),
        )
        report = render_full(res)
        out = args.out or (args.workdir / "report.txt")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(report)
        print()
        print(report)
        print(f"\n[deliver] report written to {out}")
        if args.html:
            from engine.report.html_report import render_html
            args.html.parent.mkdir(parents=True, exist_ok=True)
            args.html.write_text(render_html(res))
            print(f"[deliver] HTML report written to {args.html}")
        if args.view:
            _emit_view(res, args)
        return 0

    return 1


def _emit_view(res, args) -> None:
    """Emit the 3D viewer with the compliance summary, when geometry exists."""
    from engine.models import Verdict
    if args.building_file.suffix.lower() != ".ifc":
        print("[view] skipped: 3D view needs an IFC input (run on the .ifc, "
              "with --resolutions for location + values).")
        return
    allc = [c for v in res.checks.values() for c in v]
    n = {v: sum(c.verdict is v for c in allc) for v in
         (Verdict.PASS, Verdict.FAIL, Verdict.NEEDS_DATA)}
    summary = [f"{n[Verdict.PASS]} pass · {n[Verdict.FAIL]} deviation(s) "
               f"· {n[Verdict.NEEDS_DATA]} awaiting data"]
    devs = [c.clause_ref for c in allc if c.verdict is Verdict.FAIL][:4]
    if devs:
        summary.append("Deviations: " + ", ".join(devs))
    summary.append("DRAFT — not stamped, not for submission")
    from engine.viz.model3d import build_viewer
    args.view.parent.mkdir(parents=True, exist_ok=True)
    info = build_viewer(args.building_file, args.view,
                        title=res.building.name, summary_lines=summary)
    print(f"[deliver] 3D view written to {args.view} "
          f"({info['elements']} elements; {info['counts']})")


if __name__ == "__main__":
    sys.exit(main())
