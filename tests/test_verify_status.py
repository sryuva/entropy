"""Milestone 4 P0.2: the verification checklist tool."""
import json
from pathlib import Path

from engine.verify_status import collect, cmd_verify_status


class Args:
    def __init__(self, **kw): self.__dict__.update(kw)


def test_collect_covers_chapters_and_states():
    rows = collect()
    files = {r.file for r in rows}
    assert "ecbc/envelope.json" in files
    assert "ecbc/hvac.json" in files
    assert "ecbc/lighting.json" in files
    assert any(f.startswith("states/haryana") for f in files)


def test_everything_starts_unverified_but_sourced():
    rows = collect()
    # Nothing has been 2-person verified yet (honest current state).
    assert all(not r.verified for r in rows)
    # Every chapter clause carries a source (table/clause citation).
    chapter_rows = [r for r in rows if r.file.startswith("ecbc/")]
    assert chapter_rows and all(r.has_source for r in chapter_rows)


def test_outstanding_filter_and_json(capsys):
    assert cmd_verify_status(Args(outstanding=True, as_json=False)) == 0
    out = capsys.readouterr().out
    assert "clauses verified" in out
    assert cmd_verify_status(Args(outstanding=False, as_json=True)) == 0
    payload = json.loads(capsys.readouterr().out)
    assert isinstance(payload, list) and payload and "clause_id" in payload[0]


def test_reflects_a_recorded_verification(tmp_path, monkeypatch):
    """A clause with one verification_log entry shows as 1/2, and a fully
    verified one shows verified=True."""
    import engine.verify_status as vs
    fake = tmp_path / "schema"
    (fake / "ecbc").mkdir(parents=True)
    (fake / "states").mkdir()
    (fake / "ecbc" / "x.json").write_text(json.dumps({
        "source": "ECBC 2017",
        "clauses": [
            {"id": "a", "clause": "1.1", "table": "T1", "verified": True,
             "verification_log": [{"verifier": "A"}, {"verifier": "B"}]},
            {"id": "b", "clause": "1.2", "table": "T2", "verified": False,
             "verification_log": [{"verifier": "A"}]},
        ],
    }))
    monkeypatch.setattr(vs, "SCHEMA_DIR", fake)
    rows = {r.clause_id: r for r in vs.collect()}
    assert rows["a"].verified and rows["a"].verifiers == 2
    assert not rows["b"].verified and rows["b"].verifiers == 1
