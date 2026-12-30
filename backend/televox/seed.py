import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from argon2 import PasswordHasher
from sqlalchemy import text

from .db import engine
from .domain import Event, correlate


def uid(key: str):
    return uuid5(NAMESPACE_URL, "televox/replay/v1/" + key)


def sample():
    start = datetime(2026, 1, 5, 10, tzinfo=UTC)
    return [
        Event.model_validate(
            dict(
                id=f"record-{i}",
                time=start + timedelta(seconds=i * 10),
                host="jump01" if i < 6 else "noc01",
                address="10.211.0.21" if i < 6 else "10.211.0.20",
                actor="trainee",
                service="ssh",
                outcome=outcome,
            )
        )
        for i, outcome in enumerate(
            ["failure"] * 5 + ["success", "sudo-denied", "sudo-accepted"]
        )
    ]


def seed():
    with engine("migrator").begin() as db:
        db.execute(
            text(
                "insert into operators values ('operator',:hash,'analyst') on conflict do nothing"
            ),
            {"hash": PasswordHasher().hash(Path("runtime/operator").read_text())},
        )
        events = sample()
        for e in events:
            db.execute(
                text(
                    "insert into events(id,run,source,upstream,occurred,payload) values (:id,'replay-v1',:source,:ref,:time,cast(:data as jsonb)) on conflict do nothing"
                ),
                dict(
                    id=uid(e.id),
                    source=e.host,
                    ref=e.id,
                    time=e.time,
                    data=e.model_dump_json(),
                ),
            )
        for f in correlate(events):
            last = f.evidence[-1]
            case = uid(f.rule + last.id)
            assessment = dict(
                policy="lab-1",
                threat_confidence="medium",
                potential_impact="unknown",
                observed_impact="unknown",
                evidence_completeness="partial",
                recommendation="investigate",
                authority="none",
                missing=["Independent accounting", "Service probes"],
                reason={
                    "auth-burst": "Five failures on one target and service within 120 seconds.",
                    "related-success": "A matching account succeeded after the burst. This does not establish compromise.",
                    "unexpected-sudo-accepted": "Elevated use outside the operator baseline. Command outcome unknown.",
                }[f.rule],
            )
            added = db.execute(
                text(
                    "insert into incidents(id,run,host,rule,priority,assessment) values (:id,'replay-v1',:host,:rule,'Medium',cast(:a as jsonb)) on conflict do nothing returning id"
                ),
                dict(id=case, host=last.host, rule=f.rule, a=json.dumps(assessment)),
            ).first()
            if added:
                for event in f.evidence:
                    db.execute(
                        text("insert into evidence values (:case,:event)"),
                        dict(case=case, event=uid(event.id)),
                    )
                db.execute(
                    text("insert into inbox(incident) values (:id)"), dict(id=case)
                )
                db.execute(
                    text(
                        "insert into audit(actor,incident,message,request) values ('worker',:id,:reason,:request)"
                    ),
                    dict(
                        id=case,
                        reason=assessment["reason"],
                        request=uid("open" + str(case)),
                    ),
                )


if __name__ == "__main__":
    seed()
