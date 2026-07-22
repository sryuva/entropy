"""Verification checklist across every chapter and state file.

`verified: false` is the real bottleneck to a clean pilot/investor story.
This tool gives the two verifiers a single worklist instead of hunting
through JSON: it lists every clause, its current verification state, and how
many of the two required checks are recorded, grouped by file.

  entropy verify-status                 # full checklist
  entropy verify-status --outstanding   # only clauses still unverified
  entropy verify-status --json          # machine-readable

It never changes anything. Flipping `verified` stays with
`entropy verify-schema` (two distinct people).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schema"


@dataclass
class ClauseStatus:
    file: str
    clause_id: str
    clause_ref: str
    description: str
    verified: bool
    verifiers: int          # how many of the 2 required checks are recorded
    has_source: bool


def _clause_source(clause: dict, file_has_source: bool) -> bool:
    return bool(
        file_has_source
        or clause.get("table")
        or clause.get("tables")
        or clause.get("clause")
        or clause.get("source")
    )


def collect() -> list[ClauseStatus]:
    rows: list[ClauseStatus] = []

    for chapter in sorted((SCHEMA_DIR / "ecbc").glob("*.json")):
        data = json.loads(chapter.read_text())
        file_source = bool(data.get("source"))
        for c in data.get("clauses", []):
            log = c.get("verification_log", [])
            rows.append(ClauseStatus(
                file=f"ecbc/{chapter.name}",
                clause_id=c.get("id", "?"),
                clause_ref=c.get("clause", ""),
                description=c.get("description", ""),
                verified=bool(c.get("verified", False)),
                verifiers=len(log),
                has_source=_clause_source(c, file_source),
            ))

    for state in sorted((SCHEMA_DIR / "states").glob("*.json")):
        if state.name.startswith("_"):
            continue
        data = json.loads(state.read_text())
        file_source = bool(data.get("source") or data.get("notification"))
        # Only numeric override/additional clauses need clause-level checks.
        clauses = list(data.get("overrides", [])) + list(data.get("additional_clauses", []))
        if not clauses:
            # Sourced-but-no-deltas states still need the administrative facts
            # (applicability, climate zone) confirmed once.
            rows.append(ClauseStatus(
                file=f"states/{state.name}",
                clause_id="(administrative)",
                clause_ref="applicability + climate zone",
                description=data.get("numeric_deltas_from_ecbc2017", "") and
                "adopts ECBC 2017, no numeric deltas" or "stub",
                verified=False,
                verifiers=0,
                has_source=file_source,
            ))
            continue
        for c in clauses:
            log = c.get("verification_log", [])
            rows.append(ClauseStatus(
                file=f"states/{state.name}",
                clause_id=c.get("match") or c.get("id", "?"),
                clause_ref=c.get("clause", ""),
                description=c.get("description", ""),
                verified=bool(c.get("verified", False)),
                verifiers=len(log),
                has_source=_clause_source(c, file_source),
            ))
    return rows


def add_verify_status_parser(sub) -> None:
    p = sub.add_parser("verify-status",
                       help="checklist of every clause's verification state")
    p.add_argument("--outstanding", action="store_true",
                   help="show only clauses not yet fully verified")
    p.add_argument("--json", action="store_true", dest="as_json")


def cmd_verify_status(args) -> int:
    rows = collect()
    if getattr(args, "outstanding", False):
        rows = [r for r in rows if not r.verified]

    if getattr(args, "as_json", False):
        print(json.dumps([r.__dict__ for r in rows], indent=2))
        return 0

    total = len(collect())
    done = sum(1 for r in collect() if r.verified)
    current_file = None
    for r in rows:
        if r.file != current_file:
            current_file = r.file
            print(f"\n{r.file}")
        if r.verified:
            mark = "[x] VERIFIED"
        elif r.verifiers == 1:
            mark = "[~] 1/2 checks"
        elif r.has_source:
            mark = "[ ] sourced, 0/2"
        else:
            mark = "[!] NO SOURCE"
        ref = f"{r.clause_ref} " if r.clause_ref else ""
        print(f"  {mark:18} {r.clause_id:22} {ref}{r.description[:46]}")

    print(f"\n{done}/{total} clauses verified. "
          f"Run `entropy verify-schema <file> --clause <id> "
          f"--verifier <name> --source-checked <doc>` to record a check.")
    return 0
