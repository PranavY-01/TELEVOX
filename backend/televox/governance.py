"""Local dry-run decisions. No executor or dispatch credential."""

from datetime import datetime, timedelta
from hashlib import sha256
from threading import Lock
from typing import Literal
from uuid import UUID, uuid4

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class Proposal(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    id: UUID = Field(default_factory=uuid4)
    incident: UUID
    revision: int = Field(gt=0)
    requester: str = Field(min_length=1)
    evidence: tuple[UUID, ...] = Field(min_length=1)
    reason: str = Field(min_length=5)
    created: AwareDatetime
    policy: Literal["lab-1"] = "lab-1"
    subject: Literal["client01"] = "client01"
    unaffected: Literal["control01"] = "control01"
    target: Literal["svc-a"] = "svc-a"
    operation: Literal["temporary-test-denial"] = "temporary-test-denial"
    duration: Literal[60] = 60
    mode: Literal["dry-run"] = "dry-run"

    def digest(self):
        return sha256(self.model_dump_json().encode()).hexdigest()


class Review:
    def __init__(self, proposal: Proposal):
        self.proposal = proposal
        self.status = "pending"
        self.lock = Lock()
        self.history: list[tuple] = []

    def decide(
        self,
        *,
        actor: str,
        role: str,
        revision: int,
        digest: str,
        approve: bool,
        reason: str,
        now: datetime,
        stopped: bool = True,
    ):
        with self.lock:
            p = self.proposal
            if self.status != "pending":
                outcome = "already decided"
            elif (
                role != "approver"
                or not actor.strip()
                or actor.casefold() == p.requester.casefold()
                or not reason.strip()
            ):
                outcome = "refused"
            elif now < p.created or now >= p.created + timedelta(minutes=5):
                self.status = outcome = "expired"
            elif revision != p.revision or digest != p.digest() or stopped:
                self.status = outcome = "invalidated"
            else:
                self.status = outcome = "approved dry-run" if approve else "rejected"
            self.history.append((now, actor, outcome, reason))
            return outcome
