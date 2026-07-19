import pytest

from engine.review.workflow import Engineer, ReviewRecord, ReviewState


def _record():
    rec = ReviewRecord(project="Fixture Tower")
    rec.engineer = Engineer(name="S. Kulkarni", licence_no="PE-0117")
    return rec


def test_happy_path_to_delivered():
    rec = _record()
    rec.transition(ReviewState.IN_REVIEW, actor="pipeline")
    rec.transition(ReviewState.STAMPED, actor="S. Kulkarni", note="all clauses ok")
    rec.transition(ReviewState.DELIVERED, actor="ops")
    assert rec.state is ReviewState.DELIVERED
    assert "PE-0117" in rec.stamp_block()


def test_only_assigned_engineer_can_stamp():
    rec = _record()
    rec.transition(ReviewState.IN_REVIEW, actor="pipeline")
    with pytest.raises(ValueError, match="Only the assigned engineer"):
        rec.transition(ReviewState.STAMPED, actor="intern")


def test_cannot_deliver_unstamped():
    rec = _record()
    with pytest.raises(ValueError, match="Illegal transition"):
        rec.transition(ReviewState.DELIVERED, actor="ops")


def test_rework_bumps_revision():
    rec = _record()
    rec.transition(ReviewState.IN_REVIEW, actor="pipeline")
    rec.transition(ReviewState.CHANGES_REQUESTED, actor="S. Kulkarni", note="fix 5.2.3")
    rec.transition(ReviewState.DRAFT, actor="pipeline")
    assert rec.revision == 2


def test_review_required_before_stamp():
    rec = ReviewRecord(project="No Engineer")
    with pytest.raises(ValueError, match="without an assigned engineer"):
        rec.transition(ReviewState.IN_REVIEW, actor="pipeline")
