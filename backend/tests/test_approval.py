import sqlite3
from datetime import timedelta

import pytest
from sqlalchemy import create_engine, text

from app import auth
from app.db import SessionLocal
from app.main import api as routes
from app.models import Proof
from app.upgrade import upgrade

from .conftest import sign_in
from .test_proof import TODAY, chore, upload, url  # noqa: F401 (chore is a fixture)


def board(client):
    return client.get(f"/api/board?start={TODAY}").json()


@pytest.fixture
def sent(api, chore):  # noqa: F811
    upload(api, chore, "before")
    upload(api, chore, "after")
    return api.post(url(chore, "send")).json()


# --- signing in ---


def test_everything_needs_signing_in(visitor):
    for route in routes.routes:
        for method in route.methods - {"HEAD"}:
            path = route.path.replace("{id}", "1").replace("{day}", str(TODAY))
            path = path.replace("{slot}", "before").replace("{name}", "x.jpg")
            path = path.replace("{result}", "given")
            assert visitor.request(method, path).status_code == 401, (method, path)


def test_visitors_see_only_names(visitor):
    assert set(visitor.get("/api/signin").json()[0]) == {"id", "name", "has_pin"}


def test_pin_is_checked_and_locks(visitor, monkeypatch):
    assert sign_in(visitor, 1, "12").status_code == 422
    assert sign_in(visitor, 1, "1234").status_code == 204
    visitor.post("/api/signout")
    assert visitor.get(f"/api/board?start={TODAY}").status_code == 401
    assert sign_in(visitor, 1, "9999").status_code == 409  # can't choose it again
    for _ in range(auth.MAX_TRIES):
        assert sign_in(visitor, 1, "0000", choosing=False).status_code == 403
    assert sign_in(visitor, 1, "1234", choosing=False).status_code == 429
    later = auth.time.time() + auth.LOCK_SECONDS + 1
    monkeypatch.setattr(auth.time, "time", lambda: later)
    assert sign_in(visitor, 1, "1234", choosing=False).status_code == 204


def test_only_an_approver_resets_pins(api, boss):
    assert api.delete("/api/people/2/pin").status_code == 403
    assert boss.delete("/api/people/1/pin").status_code == 204
    assert api.get(f"/api/board?start={TODAY}").status_code == 401  # signed out
    assert sign_in(api, 1, "5678").status_code == 204


# --- approving ---


def test_points_only_after_approval(api, boss, sent):
    assert board(api)["balances"] == {}
    assert api.post(f"/api/proofs/{sent['id']}/approve").status_code == 403
    assert boss.post(f"/api/proofs/{sent['id']}/approve").json()["status"] == "approved"
    assert boss.post(f"/api/proofs/{sent['id']}/approve").status_code == 409
    assert board(api)["balances"] == {"1": 15}
    assert [p["id"] for p in api.get("/api/history").json()] == [sent["id"]]


def test_approvers_cannot_approve_their_own(boss, chore):  # noqa: F811
    upload(boss, chore, "before")
    upload(boss, chore, "after")
    mine = boss.post(url(chore, "send")).json()
    assert boss.post(f"/api/proofs/{mine['id']}/approve").status_code == 403


def test_sent_back_then_fixed_on_a_later_day(api, boss, chore, sent):  # noqa: F811
    link = f"/api/proofs/{sent['id']}/return"
    assert boss.post(link, json={"note": " "}).status_code == 422
    assert boss.post(link, json={"note": "Missed the corner"}).json()["status"] == "returned"
    assert board(api)["balances"] == {}

    old = TODAY - timedelta(days=9)
    with SessionLocal() as db:
        db.get(Proof, sent["id"]).day = old
        db.commit()
    assert board(api)["proofs"][0]["note"] == "Missed the corner"  # still listed
    assert upload(boss, chore, "after", day=old).status_code == 403  # not theirs
    assert upload(api, chore, "after", day=old).status_code == 200
    assert api.post(url(chore, "send", old)).json()["status"] == "waiting"


def test_someone_can_always_approve(api):
    body = {"name": "Person 2", "is_approver": False}
    assert api.put("/api/people/2", json=body).status_code == 409
    assert api.delete("/api/people/2").status_code == 409
    api.post("/api/people", json={"name": "Person 3", "is_approver": True})
    assert api.put("/api/people/2", json=body).status_code == 200


def test_upgrades_an_older_database(tmp_path):
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as old:
        old.executescript(
            "CREATE TABLE people (id INTEGER PRIMARY KEY, name VARCHAR(40));"
            "CREATE TABLE proofs (id INTEGER PRIMARY KEY, status VARCHAR(10));"
            "INSERT INTO people (name) VALUES ('A'), ('B'), ('C');"
        )
    engine = create_engine(f"sqlite:///{path}")
    upgrade(engine)
    upgrade(engine)  # safe to run again
    with engine.connect() as db:
        rows = db.execute(text("SELECT name, is_approver FROM people")).all()
    assert rows == [("A", 0), ("B", 1), ("C", 0)]
