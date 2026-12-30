from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from televox.api import app


def test_api():
    c = TestClient(app)
    path = "/api/v1"
    assert c.get("/health/ready").status_code == 200
    assert c.get(path + "/incidents").status_code == 401
    c.headers["origin"] = "http://127.0.0.1:5173"
    assert (
        c.post(
            path + "/auth/login",
            json={
                "login": "operator",
                "password": Path("runtime/operator").read_text(),
            },
        ).status_code
        == 200
    )
    items = c.get(path + "/incidents").json()
    assert len(items) == 3
    p = path + "/incidents/" + items[0]["id"]
    item = c.get(p).json()
    assert len(item["events"]) in (1, 5, 6)
    assert c.post(path + "/auth/logout").status_code == 403
    c.headers["x-csrf"] = c.get(path + "/auth/me").json()["csrf"]
    assert c.get(path + "/incidents/" + str(uuid4())).status_code == 404
    assert c.get(path + "/incidents?limit=201").status_code == 422
    assert (
        c.patch(
            p,
            json={"state": "monitoring", "revision": 99999, "reason": "Stale request"},
            headers={"Idempotency-Key": str(uuid4())},
        ).status_code
        == 409
    )
    assert c.post(path + "/auth/logout").status_code == 200
    assert c.get(p).status_code == 401
