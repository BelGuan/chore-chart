import pytest

from .test_approval import board


def chore(person_id, **changes):
    return {"title": "Mop", "points": 15, "days": [0], "person_id": person_id} | changes


@pytest.mark.parametrize("person_id", [2, None])  # someone else, or anyone
def test_only_admins_give_chores_to_others(api, boss, person_id):
    assert api.post("/api/chores", json=chore(person_id)).status_code == 403
    assert boss.post("/api/chores", json=chore(person_id)).status_code == 201


def test_people_manage_chores_they_gave_themselves(api):
    mine = api.post("/api/chores", json=chore(1)).json()
    url = f"/api/chores/{mine['id']}"
    assert api.put(url, json=chore(1, points=20)).json()["points"] == 20
    assert api.put(url, json=chore(2)).status_code == 403  # can't hand it to someone
    assert api.delete(url).status_code == 204


def test_people_cannot_drop_a_chore_an_admin_gave_them(api, boss):
    given = boss.post("/api/chores", json=chore(1)).json()
    url = f"/api/chores/{given['id']}"
    assert api.put(url, json=chore(1, points=500)).status_code == 403
    assert api.delete(url).status_code == 403
    assert boss.delete(url).status_code == 204


def test_the_starter_week_can_be_changed_by_its_owner(api):
    first = board(api)["chores"][0]
    assert api.put(f"/api/chores/{first['id']}", json=chore(1)).status_code == 200


def test_only_admins_manage_people(api, boss):
    new = {"name": "Person 3", "is_admin": True}
    assert api.post("/api/people", json=new).status_code == 403
    assert api.delete("/api/people/2").status_code == 403
    assert api.put("/api/people/2", json={"name": "X", "is_admin": True}).status_code == 403
    assert api.put("/api/people/1", json={"name": "Me", "is_admin": True}).status_code == 403
    assert api.put("/api/people/1", json={"name": "Me", "is_admin": False}).status_code == 200
    assert boss.put("/api/people/1", json={"name": "Me", "is_admin": True}).status_code == 200
    assert api.post("/api/people", json=new).status_code == 201
