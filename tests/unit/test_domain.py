from datetime import timedelta

import pytest
from televox.domain import Change, Event, Ticket, assess, correlate, routing_status
from televox.seed import sample


def rules(events):
    return [f.rule for f in correlate(events)]


def test_T02():
    events = sample()[:6]
    assert rules(events[:4] * 2) == []
    assert rules(events[:5]) == ["auth-burst"]
    assert rules(events[::-1] * 2) == ["auth-burst", "related-success"]
    for key, value in dict(
        actor="alice", address="10.211.0.23", service="console", host="noc01"
    ).items():
        other = Event.model_validate({**events[-1].model_dump(), key: value})
        assert rules(events[:-1] + [other]) == ["auth-burst"]
        if key != "actor":
            assert not rules(
                events[:4] + [other.model_copy(update={"outcome": "failure"})]
            )
    with pytest.raises(ValueError):
        correlate(events + [events[0].model_copy(update={"actor": "other"})])


@pytest.mark.parametrize("gap,expected", [(119, 1), (120, 1), (121, 0)])
def test_T02_window(gap, expected):
    e = sample()[:5]
    e[-1] = e[-1].model_copy(update={"time": e[0].time + timedelta(seconds=gap)})
    assert len(rules(e)) == expected


@pytest.mark.parametrize(
    "gap,expected", [(-50, 1), (0, 1), (1, 2), (299, 2), (300, 2), (301, 1)]
)
def test_T02_success(gap, expected):
    e = sample()[:6]
    e[-1] = e[-1].model_copy(update={"time": e[4].time + timedelta(seconds=gap)})
    assert len(rules(e)) == expected


def test_T03():
    e = sample()[-1]
    assert rules(sample()[6:]) == ["unexpected-sudo-accepted"]
    assert not rules([e.model_copy(update={"actor": "operator"})])
    assert rules([e.model_copy(update={"outcome": "admin-added"})]) == [
        "unexpected-admin-added"
    ]
    for outcome in ("command-failed", "group-added", "sudo-denied"):
        assert not rules([e.model_copy(update={"outcome": outcome})])


def test_T15():
    now = sample()[0].time
    fields = dict(actor="operator", target="R3", category="acl", scope="permit test")
    change = Change.model_validate(dict(fields, time=now))
    ticket = Ticket.model_validate(
        dict(fields, start=now, end=now + timedelta(hours=1), approved=now)
    )

    def check(tickets, healthy=True):
        a = assess(change, tickets, healthy)
        assert a["authority"] == "none"
        return a

    assert check([ticket])["recommendation"] == "observe"
    assert check([])["status"] == "no_record"
    for field in fields:
        assert check([ticket.model_copy(update={field: "other"})])["reasons"] == [field]
    assert check([ticket.model_copy(update={"end": now})])["reasons"] == ["window"]
    assert check([ticket.model_copy(update={"approved": now + timedelta(seconds=1)})])[
        "reasons"
    ] == ["approval time"]
    assert check(None)["status"] == "unknown"
    assert check([ticket], False)["priority"] == "Critical"
    assert check([ticket], False)["status"] == "matched"


def test_T08():
    now = sample()[0].time
    assert routing_status(now - timedelta(seconds=45), None, now) == "unknown"
    assert routing_status(now, None, now) == "normal"
    for age, state in [(59, "converging"), (60, "persistent")]:
        assert routing_status(now, now - timedelta(seconds=age), now) == state
