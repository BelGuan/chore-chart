import pytest

BOARD = "/api/board?start=2026-01-05"


def chore(**changes):
    return {"title": "Mop", "points": 15, "days": [3, 0, 3], "person_id": 1} | changes


def test_starts_with_a_week_of_chores(api):
    board = api.get(BOARD).json()
    assert board["people"][0]["name"] == "Person 1"
    assert {d for c in board["chores"] for d in c["days"]} == set(range(7))


def test_add_edit_delete_chore(boss):
    made = boss.post("/api/chores", json=chore(title="  Mop  "))
    assert made.status_code == 201
    assert made.json()["title"] == "Mop"
    assert made.json()["days"] == [0, 3]
    url = f"/api/chores/{made.json()['id']}"
    assert boss.put(url, json=chore(points=30)).json()["points"] == 30
    assert boss.delete(url).status_code == 204
    assert boss.delete(url).status_code == 404


@pytest.mark.parametrize(
    "bad", [{"title": "  "}, {"points": 0}, {"days": []}, {"days": [7]}]
)
def test_rejects_bad_chores(boss, bad):
    assert boss.post("/api/chores", json=chore(**bad)).status_code == 422


def test_rejects_unknown_person(boss):
    assert boss.post("/api/chores", json=chore(person_id=999)).status_code == 404


def test_removing_a_person_keeps_their_chores(boss):
    board = boss.get(BOARD).json()
    assert boss.delete("/api/people/1").status_code == 204
    after = boss.get(BOARD).json()
    assert len(after["chores"]) == len(board["chores"])
    assert all(c["person_id"] is None for c in after["chores"])
    assert boss.delete("/api/people/2").status_code == 409  # yourself
