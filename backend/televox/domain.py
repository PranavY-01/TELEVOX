from datetime import datetime, timedelta
from ipaddress import IPv4Address
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str = Field(pattern=r"^[a-z0-9-]{1,64}$")
    host: Literal["jump01", "noc01"]
    time: AwareDatetime
    address: IPv4Address
    service: Literal["ssh", "console"]
    actor: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,31}$")
    outcome: Literal[
        "failure",
        "success",
        "sudo-denied",
        "sudo-accepted",
        "command-failed",
        "admin-added",
        "group-added",
    ]


class Finding(BaseModel):
    rule: str
    evidence: list[Event]


def correlate(events: list[Event]) -> list[Finding]:
    """One trusted replay run. Recompute by occurrence time on late arrival."""
    seen: dict[str, Event] = {}
    for event in events:
        if seen.setdefault(event.id, event) != event:
            raise ValueError("conflicting event identity")
    failures: dict[tuple, list[Event]] = {}
    bursts: dict[tuple, list[Finding]] = {}
    results = []
    for event in sorted(
        seen.values(), key=lambda x: (x.time, x.outcome != "failure", x.id)
    ):
        key = (event.host, event.address, event.service)
        if event.outcome == "failure":
            window = failures[key] = [
                e
                for e in failures.get(key, [])
                if event.time - e.time <= timedelta(seconds=120)
            ] + [event]
            if len(window) >= 5:
                finding = Finding(rule="auth-burst", evidence=window)
                bursts.setdefault(key, []).append(finding)
                results.append(finding)
        elif event.outcome == "success":
            for burst in reversed(bursts.get(key, [])):
                age = (event.time - burst.evidence[-1].time).total_seconds()
                if 0 < age <= 300 and any(
                    e.actor == event.actor for e in burst.evidence
                ):
                    results.append(
                        Finding(
                            rule="related-success", evidence=burst.evidence + [event]
                        )
                    )
                    break
        elif event.outcome == "admin-added" or (
            event.outcome == "sudo-accepted" and event.actor != "operator"
        ):
            results.append(
                Finding(rule="unexpected-" + event.outcome, evidence=[event])
            )
    return results


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid")
    actor: str | None
    target: str
    category: str
    scope: str
    time: AwareDatetime


class Ticket(BaseModel):
    actor: str
    target: str
    category: str
    scope: str
    start: AwareDatetime
    end: AwareDatetime
    approved: AwareDatetime | None


def assess(
    change: Change,
    tickets: list[Ticket] | None,
    healthy: bool | None,
    critical: bool = True,
) -> dict:
    reasons = []
    if tickets is None or not change.actor or len(tickets) > 1:
        status = "unknown"
        reasons.append("Check provider, attribution and overlapping approvals")
    elif not tickets:
        status = "no_record"
        reasons.append("No relevant ticket returned")
    else:
        t = tickets[0]
        reasons = [
            k
            for k in ("actor", "target", "category", "scope")
            if getattr(t, k) != getattr(change, k)
        ]
        if not t.start <= change.time < t.end:
            reasons.append("window")
        if not t.approved or t.approved > change.time:
            reasons.append("approval time")
        status = "mismatch" if reasons else "matched"
    normal = status == "matched" and healthy is True
    outage = healthy is False
    if healthy is None:
        reasons.append("Missing probe")
    if outage:
        reasons.append("Independent probe failed, cause unknown")
    return dict(
        policy="lab-1",
        status=status,
        reasons=reasons,
        threat_confidence="unknown",
        potential_impact="critical" if critical else "low",
        observed_impact="unknown"
        if healthy is None
        else "unavailable"
        if outage
        else "none observed",
        evidence_completeness="partial"
        if status == "unknown" or healthy is None
        else "complete",
        priority=("Critical" if critical else "High")
        if outage
        else "Low"
        if normal
        else "Medium",
        recommendation="observe"
        if normal
        else "escalate outage"
        if outage
        else "investigate",
        authority="none",
    )


def routing_status(last: datetime | None, onset: datetime | None, now: datetime) -> str:
    if not last or not 0 <= (now - last).total_seconds() < 45:
        return "unknown"
    if onset is None:
        return "normal"
    if onset > last:
        return "unknown"
    return "converging" if (last - onset).total_seconds() < 60 else "persistent"
