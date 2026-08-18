"""MVP CLI.

  entropy template --out examples/new_building.json
  entropy gaps examples/sample_building.json
  entropy check examples/sample_building.json --html out/report.html
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from engine.check.envelope import check_envelope
from engine.check.lighting import check_lighting
from engine.ingest.resolve import apply_resolutions, write_gap_file
from engine.intake import blank_template, parse_building
from engine.models import Building
from engine.report.render import render_html, render_text


def _load_building(path: Path) -> Building:
    """Load the MVP JSON contract, ignoring intake-only underscore keys."""
    return parse_building(json.loads(path.read_text()))


def _run_checks(building: Building):
    return [*check_envelope(building), *check_lighting(building)]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="entropy",
        description="MVP ECBC draft compliance checker: JSON in, clause-cited report out.",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("template", help="write a blank manual intake JSON template")
    t.add_argument("--out", type=Path, default=Path("examples/mvp_intake.json"))

    g = sub.add_parser("gaps", help="write a NEEDS_DATA gap file for a building JSON")
    g.add_argument("building_json", type=Path)
    g.add_argument("--out", type=Path, default=None)

    c = sub.add_parser("check", help="run envelope + lighting checks and render a draft report")
    c.add_argument("building_json", type=Path)
    c.add_argument("--resolutions", type=Path, default=None,
                   help="filled gap file from `entropy gaps`")
    c.add_argument("--zone", default=None,
                   help="override city-derived ECBC climate zone")
    c.add_argument("--reviewer", default="UNASSIGNED")
    c.add_argument("--licence", default="-")
    c.add_argument("--out", type=Path, default=None,
                   help="write the text report to this path")
    c.add_argument("--html", type=Path, default=None,
                   help="write a browser-openable HTML report to this path")

    args = p.parse_args(argv)

    if args.cmd == "template":
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(blank_template(), indent=2))
        print(f"blank intake template written to {args.out}")
        return 0

    if args.cmd == "gaps":
        building = _load_building(args.building_json)
        out = args.out or args.building_json.with_suffix(".gaps.json")
        n = write_gap_file(building, out)
        print(f"{n} gap(s) written to {out}")
        print("Fill 'value' AND 'source' for each gap, then:")
        print(f"  entropy check {args.building_json} --resolutions {out}")
        return 0

    if args.cmd == "check":
        building = _load_building(args.building_json)
        if args.zone:
            building.zone = args.zone
        if args.resolutions:
            if not args.resolutions.exists():
                raise FileNotFoundError(f"Resolution file not found: {args.resolutions}")
            building, notes = apply_resolutions(building, args.resolutions)
            if notes:
                print(f"applied {len(notes)} human-supplied resolution(s)")
        checks = _run_checks(building)
        text = render_text(building, checks, reviewer=args.reviewer,
                           licence_no=args.licence)
        print(text)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text)
            print(f"\ntext report written to {args.out}")
        if args.html:
            args.html.parent.mkdir(parents=True, exist_ok=True)
            args.html.write_text(render_html(
                building, checks, reviewer=args.reviewer,
                licence_no=args.licence,
            ))
            print(f"HTML report written to {args.html}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
