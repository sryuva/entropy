"""Overlay mechanism proof using the _test_dummy fixture (nonsense values,
clearly labeled). Real states stay stubs until values are transcribed from
their notification documents and 2-person verified."""
import json
from pathlib import Path

import pytest

from engine.check.generic import check_chapter
from engine.models import Building, Verdict

FIXTURE = Path(__file__).resolve().parent.parent / "examples" / "skyline_one.json"


def _building():
    return Building(**json.loads(FIXTURE.read_text()))


def test_dummy_override_replaces_limit():
    b = _building()
    # dummy state raises the wall limit to nonsense 999 -> must PASS trivially
    # NOTE: uses hvac.json chapter? overrides target envelope ids; use envelope via generic
    checks = check_chapter(b, "hvac.json", state="_test_dummy")
    extra = next(c for c in checks if c.clause_id == "_dummy_extra")
    assert extra.limit == 999.0
    assert extra.verdict is Verdict.PASS
    assert extra.schema_verified is False


def test_unknown_state_fails_loudly():
    b = _building()
    with pytest.raises(KeyError, match="No state overlay"):
        check_chapter(b, "hvac.json", state="atlantis")


def test_pilot_state_stubs_have_no_values_yet():
    states_dir = Path(__file__).resolve().parent.parent / "schema" / "states"
    for name in ("haryana", "maharashtra", "gujarat", "telangana", "karnataka"):
        data = json.loads((states_dir / f"{name}.json").read_text())
        # No numeric override values may exist without a per-value transcription
        # + 2-person check; these states currently carry no numeric deltas.
        assert data["overrides"] == [], f"{name} has values without transcription!"
        assert data["additional_clauses"] == []
        # Every state file must carry a citation, either the legacy top-level
        # `source` (stubs) or the structured `notification.citation` (sourced).
        citation = data.get("source") or data.get("notification", {}).get("citation")
        assert citation, f"{name} has no citation"


def test_sourced_states_declare_no_numeric_deltas():
    """Haryana/Karnataka/Telangana are sourced and explicitly adopt ECBC 2017
    with no numeric limit changes. If someone later adds override values, they
    must also change numeric_deltas_from_ecbc2017 away from a 'none' string,
    which forces a conscious, cited decision."""
    states_dir = Path(__file__).resolve().parent.parent / "schema" / "states"
    for name in ("haryana", "karnataka", "telangana"):
        data = json.loads((states_dir / f"{name}.json").read_text())
        deltas = data.get("numeric_deltas_from_ecbc2017", "")
        if data["overrides"]:
            assert "none" not in deltas.lower(), (
                f"{name} has overrides but still claims no numeric deltas")
        else:
            assert "none" in deltas.lower()
        assert data.get("applicability", {}).get("citation")
