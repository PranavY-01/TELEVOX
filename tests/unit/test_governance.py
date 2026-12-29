from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from televox.governance import Proposal, Review


def test_T09():
    now = datetime.now(UTC)
    p = Proposal(
        incident=uuid4(),
        revision=1,
        requester="a",
        evidence=(uuid4(),),
        reason="Test only",
        created=now,
    )
    args = dict(
        actor="b",
        role="approver",
        revision=1,
        digest=p.digest(),
        approve=True,
        reason="Verified",
        now=now,
        stopped=False,
    )
    for changes, expected in [
        (dict(actor="a"), "refused"),
        (dict(role="admin"), "refused"),
        (dict(approve=False), "rejected"),
        (dict(stopped=True), "invalidated"),
        (dict(revision=2), "invalidated"),
        (dict(digest="changed"), "invalidated"),
        (dict(now=now + timedelta(minutes=5)), "expired"),
    ]:
        assert Review(p).decide(**(args | changes)) == expected
    review = Review(p)
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda _: review.decide(**args), range(8)))
    assert results.count("approved dry-run") == 1
    assert results.count("already decided") == 7
    for field, value in [
        ("target", "r1"),
        ("subject", "control01"),
        ("mode", "live"),
        ("duration", 301),
    ]:
        with pytest.raises(ValueError):
            Proposal.model_validate(p.model_dump() | {field: value})
