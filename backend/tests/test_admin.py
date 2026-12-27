import pytest

from .test_approval import board


def chore(person_id, **changes):
    return {"title": "Mop", "points": 15, "days": [0], "person_id": person_id} | changes


@pytest.mark.parametrize("person_id", [1, 2, None])  # me, someone else, anyone
def test_only_admins_add_change_and_delete_chores(api, boss, person_id):
    assert api.post("/api/chores", json=chore(person_id)).status_code == 403
    made = boss.post("/api/chores", json=chore(person_id))
    assert made.status_code == 201
    url = f"/api/chores/{made.json()['id']}"
    assert api.put(url, json=chore(person_id, points=500)).status_code == 403
    assert api.delete(url).status_code == 403
    assert boss.put(url, json=chore(person_id, points=20)).json()["points"] == 20
    assert boss.delete(url).status_code == 204


def test_starter_chores_are_admin_only_too(api):
    first = board(api)["chores"][0]
    assert api.delete(f"/api/chores/{first['id']}").status_code == 403


def test_only_admins_manage_people(api, boss):
    new = {"name": "Person 3", "is_admin": True}
    assert api.post("/api/people", json=new).status_code == 403
    assert api.delete("/api/people/2").status_code == 403
    assert api.put("/api/people/2", json={"name": "X", "is_admin": True}).status_code == 403
    assert api.put("/api/people/1", json={"name": "Me", "is_admin": True}).status_code == 403
    assert api.put("/api/people/1", json={"name": "Me", "is_admin": False}).status_code == 200
    assert boss.put("/api/people/1", json={"name": "Me", "is_admin": True}).status_code == 200
    assert api.post("/api/people", json=new).status_code == 201
