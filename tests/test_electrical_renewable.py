"""Milestone 4 P1: §7 electrical + §7.2.8 renewable chapters."""
import json
from pathlib import Path

from engine.models import Building
from engine.check.generic import check_chapter

DATA = json.loads((Path(__file__).resolve().parent.parent /
                   "examples" / "skyline_one.json").read_text())


def _b(**over):
    return Building(**{**DATA, **over})


# -- §7 electrical -----------------------------------------------------------
def test_electrical_missing_inputs_are_needs_data():
    checks = check_chapter(_b(), "electrical.json")
    assert len(checks) == 8
    assert all(c.verdict.value == "NEEDS_DATA" for c in checks)  # never guessed


def test_electrical_real_verdicts_when_supplied():
    b = _b(extras={"power_factor": 0.98, "distribution_loss_percent": 2.5,
                   "motor_ie_class": 3, "transformer_star_rating": 4})
    by = {c.parameter: c for c in check_chapter(b, "electrical.json")}
    assert by["power_factor"].verdict.value == "PASS"        # 0.98 >= 0.97 (ecbc)
    assert by["transformer_star_rating"].verdict.value == "PASS"
    assert by["distribution_loss_percent"].verdict.value == "PASS"  # 2.5 <= 3.0


def test_electrical_power_factor_tightens_by_tier():
    b = _b(compliance_level="super_ecbc", extras={"power_factor": 0.98})
    pf = next(c for c in check_chapter(b, "electrical.json")
              if c.parameter == "power_factor")
    assert pf.limit == 0.99 and pf.verdict.value == "FAIL"   # 0.98 < 0.99 (super)


def test_electrical_all_values_unverified():
    assert all(not c.schema_verified for c in check_chapter(_b(), "electrical.json"))


# -- §7.2.8 renewable --------------------------------------------------------
def test_renewable_not_applicable_at_base_ecbc():
    r = check_chapter(_b(), "renewable.json")
    assert len(r) == 1 and r[0].verdict.value == "N/A"       # no requirement at ECBC


def test_renewable_required_at_ecbc_plus():
    b = _b(compliance_level="ecbc_plus",
           extras={"renewable_contribution_percent": 1.5})
    c = check_chapter(b, "renewable.json")[0]
    assert c.limit == 2.0 and c.verdict.value == "FAIL"      # 1.5% < 2% required


def test_renewable_super_ecbc_threshold():
    b = _b(compliance_level="super_ecbc",
           extras={"renewable_contribution_percent": 5.0})
    c = check_chapter(b, "renewable.json")[0]
    assert c.limit == 4.0 and c.verdict.value == "PASS"      # 5% >= 4%


def test_renewable_flags_ambiguities_in_schema():
    schema = json.loads((Path(__file__).resolve().parent.parent /
                         "schema" / "ecbc" / "renewable.json").read_text())
    # the higher large-building thresholds and REGZ rule must be flagged, not silently dropped
    assert schema["flagged_ambiguities"]
    assert schema["clauses_deferred"]
