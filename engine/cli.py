"""CLI: python -m engine.cli check examples/sample_building.json [--zone composite]"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from engine.check.envelope import check_envelope
from engine.check.lighting import check_lighting
from engine.models import Building
from engine.report.render import render_text


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="entropy")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="run prescriptive envelope + lighting checks")
    c.add_argument("building_json", type=Path)
    c.add_argument("--zone", default=None, help="override climate zone")
    c.add_argument("--reviewer", default="UNASSIGNED")
    c.add_argument("--licence", default="-")
    args = p.parse_args(argv)

    data = json.loads(args.building_json.read_text())
    building = Building(**data)
    if args.zone:
        building.zone = args.zone
    checks = check_envelope(building) + check_lighting(building)
    print(render_text(building, checks, reviewer=args.reviewer,
                      licence_no=args.licence))
    return 0


if __name__ == "__main__":
    sys.exit(main())
