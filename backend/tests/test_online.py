"""The household code, and moving a chart from this computer to the online database."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app import household, main
from app.db import Base, SessionLocal, connect_to, engine
from app.main import app
from app.models import Login, Person
from app.move_online import move

from .conftest import CODE, sign_in
from .test_approval import board
from .test_proof import chore, upload  # noqa: F401 (chore is a fixture)


def test_strangers_see_no_names(stranger):
    assert stranger.get("/api/signin").status_code == 401
    body = {"person_id": 1, "pin": "1234", "choosing": True}
    assert stranger.post("/api/signin", json=body).status_code == 401
    assert stranger.get("/api/health").json() == {"ok": True}
    assert stranger.get("/openapi.json").status_code == 404


def test_code_lets_a_device_in(stranger):
    assert stranger.post("/api/household", json={"code": "wrong"}).status_code == 403
    typed_on_a_phone = " Purple-Kettle-42 "
    entered = stranger.post("/api/household", json={"code": typed_on_a_phone})
    assert entered.status_code == 204
    assert CODE not in entered.headers["set-cookie"]
    assert "HttpOnly" in entered.headers["set-cookie"]
    assert len(stranger.get("/api/signin").json()) == 2


def test_changing_the_code_locks_every_device(api, monkeypatch):
    monkeypatch.setenv("HOUSEHOLD_CODE", "green-teapot-77")
    assert api.get("/api/board?start=2027-01-04").status_code == 401
    assert api.get("/api/signin").status_code == 401


def test_too_many_wrong_codes(stranger, api):
    other = TestClient(app)
    for _ in range(household.MAX_WRONG):
        other.post("/api/household", json={"code": "wrong"})
    assert other.post("/api/household", json={"code": CODE}).status_code == 429
    assert api.get("/api/signin").status_code == 200  # devices already in aren't affected


def test_no_code_needed_when_none_is_set(stranger, monkeypatch):
    monkeypatch.delenv("HOUSEHOLD_CODE")
    assert stranger.get("/api/signin").status_code == 200


@pytest.mark.parametrize("code", ["", "short"])
def test_will_not_start_online_without_a_good_code(monkeypatch, code):
    monkeypatch.setattr(main, "ONLINE", True)
    monkeypatch.setenv("HOUSEHOLD_CODE", code)
    with pytest.raises(RuntimeError):
        with TestClient(app):
            pass


def test_moving_a_chart(api, boss, chore, tmp_path):
    photo = upload(api, chore).json()["photo"]
    picture = api.get(f"/api/photos/{photo}").content
    before = board(api)

    # Send it out to a file, empty the main database, and bring it back.
    file = connect_to(f"sqlite:///{tmp_path}/moved.db")
    copied = move(engine, file)
    assert (copied["people"], copied["photos"], "logins" in copied) == (2, 1, False)
    Base.metadata.drop_all(engine)
    move(file, engine)
    with SessionLocal() as db:
        assert db.scalars(select(Login)).all() == []

    # The PIN came along, and nothing else changed.
    assert sign_in(api, 1, choosing=False).status_code == 204
    assert board(api) == before
    assert api.get(f"/api/photos/{photo}").content == picture
    # New rows don't collide with the numbers that were moved.
    assert sign_in(boss, 2, choosing=False).status_code == 204
    new = boss.post("/api/people", json={"name": "Someone", "is_admin": False})
    assert new.status_code == 201 and new.json()["id"] == 3


def test_moving_never_overwrites(api, tmp_path):
    file = connect_to(f"sqlite:///{tmp_path}/other.db")
    move(engine, file)
    with pytest.raises(ValueError):
        move(engine, file)
    with SessionLocal() as db:
        assert db.query(Person).count() == 2
