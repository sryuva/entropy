"""Two-person schema verification.

`verified: false` flips to true ONLY when two distinct humans have each
recorded that they checked the value against the cited source document.
Each run records one verifier; the flag flips automatically on the second.

  entropy verify-schema schema/ecbc/envelope.json --clause roof_u_value \
      --verifier "Harshit Saini" --source-checked "ECBC 2017 (BEE), Table 4-1"

Refuses to record: a verifier with no name, a duplicate verifier, or a
clause with no source citation to check against.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path


def verify_clause(schema_path: Path, clause_id: str, verifier: str,
                  source_checked: str) -> dict:
    verifier = verifier.strip()
    if not verifier:
        raise ValueError("Verifier name required.")
    if not source_checked.strip():
        raise ValueError(
            "You must state the source document you checked against "
            "(e.g. 'ECBC 2017 (BEE), Table 4-2')."
        )
    data = json.loads(schema_path.read_text())
    clauses = data.get("clauses", [])
    clause = next((c for c in clauses if c.get("id") == clause_id), None)
    if clause is None:
        raise KeyError(f"No clause '{clause_id}' in {schema_path.name}. "
                       f"Available: {[c['id'] for c in clauses]}")
    if not (data.get("source") or clause.get("table") or clause.get("clause")):
        raise ValueError("Clause has no source citation to verify against.")

    log = clause.setdefault("verification_log", [])
    if any(v["verifier"].lower() == verifier.lower() for v in log):
        raise ValueError(f"'{verifier}' has already verified this clause. "
                         "The second check must be a different person.")
    log.append({"verifier": verifier, "date": date.today().isoformat(),
                "source_checked": source_checked})
    if len(log) >= 2:
        clause["verified"] = True
    schema_path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    return {"clause": clause_id, "verifiers": len(log),
            "verified": clause.get("verified", False)}


def add_verify_parser(sub) -> None:
    v = sub.add_parser("verify-schema",
                       help="record a human verification of a schema value")
    v.add_argument("schema_file", type=Path)
    v.add_argument("--clause", required=True, help="clause id to verify")
    v.add_argument("--verifier", required=True, help="your name")
    v.add_argument("--source-checked", required=True,
                   help="the document + table you checked against")


def cmd_verify(args) -> int:
    res = verify_clause(args.schema_file, args.clause, args.verifier,
                        args.source_checked)
    status = "VERIFIED (2-person check complete)" if res["verified"] \
        else f"recorded ({res['verifiers']}/2 verifiers)"
    print(f"{res['clause']}: {status}")
    return 0
