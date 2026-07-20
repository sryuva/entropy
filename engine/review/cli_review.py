"""Reviewer-facing commands for the stamp workflow.

  entropy review <record.json> --show
  entropy review <record.json> --assign "S. Kulkarni" --licence PE-0117 --email x@y
  entropy review <record.json> --start --actor pipeline
  entropy review <record.json> --stamp --actor "S. Kulkarni" --note "all clauses ok"
  entropy review <record.json> --request-changes --actor "S. Kulkarni" --note "fix 5.2.3"
  entropy review <record.json> --deliver --actor ops

The state machine in workflow.py enforces legality; this module only
translates a reviewer's intent into transitions and persists the audit trail.
"""
from __future__ import annotations

from pathlib import Path

from engine.review.workflow import Engineer, ReviewRecord, ReviewState


def cmd_review(args) -> int:
    path: Path = args.record
    if path.exists():
        rec = ReviewRecord.load(path)
    else:
        if not args.project:
            print(f"No record at {path}. Create one with --project NAME.")
            return 2
        rec = ReviewRecord(project=args.project)

    if args.assign:
        rec.engineer = Engineer(name=args.assign, licence_no=args.licence or "-",
                                email=args.email or "")
        print(f"Assigned engineer: {rec.engineer.name} ({rec.engineer.licence_no})")

    try:
        if args.start:
            rec.transition(ReviewState.IN_REVIEW, actor=args.actor or "pipeline",
                           note=args.note or "")
        if args.stamp:
            rec.transition(ReviewState.STAMPED, actor=args.actor or "",
                           note=args.note or "")
        if args.request_changes:
            rec.transition(ReviewState.CHANGES_REQUESTED, actor=args.actor or "",
                           note=args.note or "")
            rec.transition(ReviewState.DRAFT, actor=args.actor or "",
                           note="rework opened")
        if args.deliver:
            rec.transition(ReviewState.DELIVERED, actor=args.actor or "ops",
                           note=args.note or "")
    except ValueError as exc:
        print(f"REFUSED: {exc}")
        return 1

    rec.save(path)
    print(f"State: {rec.state.value} (revision {rec.revision})")
    if args.show or not any([args.assign, args.start, args.stamp,
                             args.request_changes, args.deliver]):
        print()
        print(rec.stamp_block())
        for e in rec.events:
            print(f"  {e.at}  {e.from_state} -> {e.to_state}  by {e.actor}"
                  + (f"  ({e.note})" if e.note else ""))
    return 0


def add_review_parser(sub) -> None:
    r = sub.add_parser("review", help="engineer review/stamp workflow")
    r.add_argument("record", type=Path, help="review record JSON (audit trail)")
    r.add_argument("--project", default=None, help="project name when creating")
    r.add_argument("--show", action="store_true")
    r.add_argument("--assign", default=None, help="assign engineer by name")
    r.add_argument("--licence", default=None)
    r.add_argument("--email", default=None)
    r.add_argument("--start", action="store_true", help="move DRAFT -> IN_REVIEW")
    r.add_argument("--stamp", action="store_true", help="assigned engineer stamps")
    r.add_argument("--request-changes", action="store_true")
    r.add_argument("--deliver", action="store_true")
    r.add_argument("--actor", default=None, help="who is acting (must match engineer to stamp)")
    r.add_argument("--note", default=None)
