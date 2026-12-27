import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

import pytest
from fastapi.testclient import TestClient

from app.db import Base, engine
from app.main import app


@pytest.fixture
def api():
    Base.metadata.drop_all(engine)
    with TestClient(app) as client:
        yield client


def chore(**changes):
    return {"title": "Mop", "points": 15, "days": [3, 0, 3], "person_id": None} | changes


def test_starts_with_a_week_of_chores(api):
    board = api.get("/api/board").json()
    assert board["people"][0]["name"] == "Person 1"
    assert {d for c in board["chores"] for d in c["days"]} == set(range(7))


def test_add_edit_delete_chore(api):
    made = api.post("/api/chores", json=chore(title="  Mop  "))
    assert made.status_code == 201
    assert made.json()["title"] == "Mop"
    assert made.json()["days"] == [0, 3]
    url = f"/api/chores/{made.json()['id']}"
    assert api.put(url, json=chore(points=30)).json()["points"] == 30
    assert api.delete(url).status_code == 204
    assert api.delete(url).status_code == 404


@pytest.mark.parametrize(
    "bad", [{"title": "  "}, {"points": 0}, {"days": []}, {"days": [7]}]
)
def test_rejects_bad_chores(api, bad):
    assert api.post("/api/chores", json=chore(**bad)).status_code == 422


def test_rejects_unknown_person(api):
    assert api.post("/api/chores", json=chore(person_id=999)).status_code == 404


def test_removing_a_person_keeps_their_chores(api):
    board = api.get("/api/board").json()
    me = board["people"][0]["id"]
    assert api.delete(f"/api/people/{me}").status_code == 204
    after = api.get("/api/board").json()
    assert len(after["chores"]) == len(board["chores"])
    assert all(c["person_id"] is None for c in after["chores"])
    last = after["people"][0]["id"]
    assert api.delete(f"/api/people/{last}").status_code == 409
