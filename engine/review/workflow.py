"""Stamp-as-a-service review workflow.

State machine for the engineer sign-off gate. A package cannot reach
DELIVERED without a licensed engineer's recorded approval - this module is
the code enforcement of that rule.

States: DRAFT -> IN_REVIEW -> (CHANGES_REQUESTED -> DRAFT)* -> STAMPED -> DELIVERED
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path


class ReviewState(str, Enum):
    DRAFT = "DRAFT"
    IN_REVIEW = "IN_REVIEW"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    STAMPED = "STAMPED"
    DELIVERED = "DELIVERED"


_ALLOWED = {
    ReviewState.DRAFT: {ReviewState.IN_REVIEW},
    ReviewState.IN_REVIEW: {ReviewState.CHANGES_REQUESTED, ReviewState.STAMPED},
    ReviewState.CHANGES_REQUESTED: {ReviewState.DRAFT},
    ReviewState.STAMPED: {ReviewState.DELIVERED},
    ReviewState.DELIVERED: set(),
}


@dataclass
class Engineer:
    name: str
    licence_no: str
    email: str = ""


@dataclass
class ReviewEvent:
    at: str
    actor: str
    from_state: str
    to_state: str
    note: str = ""


@dataclass
class ReviewRecord:
    project: str
    revision: int = 1
    state: ReviewState = ReviewState.DRAFT
    engineer: Engineer | None = None
    events: list[ReviewEvent] = field(default_factory=list)

    def transition(self, to: ReviewState, actor: str, note: str = "") -> None:
        if to not in _ALLOWED[self.state]:
            raise ValueError(
                f"Illegal transition {self.state.value} -> {to.value}. "
                f"Allowed: {sorted(s.value for s in _ALLOWED[self.state])}"
            )
        if to is ReviewState.IN_REVIEW and self.engineer is None:
            raise ValueError("Cannot enter IN_REVIEW without an assigned engineer.")
        if to is ReviewState.STAMPED and actor != self.engineer.name:
            raise ValueError(
                f"Only the assigned engineer ({self.engineer.name}) can stamp. "
                f"Got actor '{actor}'."
            )
        if to is ReviewState.DRAFT:  # rework loop
            self.revision += 1
        self.events.append(ReviewEvent(
            at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            actor=actor, from_state=self.state.value, to_state=to.value,
            note=note,
        ))
        self.state = to

    # -- persistence -------------------------------------------------------
    def save(self, path: Path) -> None:
        path.write_text(json.dumps(asdict(self), default=str, indent=2))

    @classmethod
    def load(cls, path: Path) -> "ReviewRecord":
        raw = json.loads(path.read_text())
        rec = cls(project=raw["project"], revision=raw["revision"],
                  state=ReviewState(raw["state"]))
        if raw.get("engineer"):
            rec.engineer = Engineer(**raw["engineer"])
        rec.events = [ReviewEvent(**e) for e in raw.get("events", [])]
        return rec

    # -- report integration ------------------------------------------------
    def stamp_block(self) -> str:
        if self.state not in (ReviewState.STAMPED, ReviewState.DELIVERED):
            return ("Engineer sign-off: PENDING - this package has not been "
                    "stamped and is not valid for submission.")
        stamped = next(e for e in reversed(self.events)
                       if e.to_state == ReviewState.STAMPED.value)
        return (f"Stamped by {self.engineer.name}, licence {self.engineer.licence_no}, "
                f"on {stamped.at} (revision {self.revision}). "
                "Valid for authority submission.")
