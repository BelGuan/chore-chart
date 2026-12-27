from fastapi.testclient import TestClient

from app.main import app
from app.seed import IDEAS

from .test_approval import board


def pick(idea):
    return {"id": idea["id"], "cost": idea["cost"]}


def test_starts_with_ideas_that_nobody_owes(api):
    assert len(board(api)["ideas"]) == len(IDEAS)
    assert board(api)["rewards"] == []


def test_anyone_can_add_edit_and_delete_ideas(api, boss):
    made = api.post("/api/ideas", json={"title": "Sushi", "cost": 120}).json()
    url = f"/api/ideas/{made['id']}"
    assert boss.put(url, json={"title": "Sushi night", "cost": 130}).json()["cost"] == 130
    assert api.delete(url).status_code == 204
    assert api.delete(url).status_code == 404


def test_cleared_list_stays_clear_until_asked(api):
    assert api.delete("/api/ideas").status_code == 204
    with TestClient(app):  # the site restarts
        pass
    assert board(api)["ideas"] == []
    api.post("/api/ideas/starter")
    api.post("/api/ideas/starter")  # no doubles
    assert len(board(api)["ideas"]) == len(IDEAS)


def test_offering_moves_ideas_to_my_rewards(api, boss):
    first, second, *rest = board(boss)["ideas"]
    assert boss.post("/api/ideas/offer", json=[pick(first), pick(second)]).status_code == 204
    after = board(api)
    assert [r["person_id"] for r in after["rewards"]] == [2, 2]
    assert after["ideas"] == rest


def test_offering_at_an_old_price_changes_nothing(api, boss):
    first, second, *_ = before = board(boss)["ideas"]
    api.put(f"/api/ideas/{second['id']}", json={"title": second["title"], "cost": 1})
    assert boss.post("/api/ideas/offer", json=[pick(first), pick(second)]).status_code == 409
    after = board(boss)
    assert len(after["ideas"]) == len(before) and after["rewards"] == []


def test_delete_all_only_clears_my_rewards(api, boss):
    for client in (api, boss, boss):
        client.post("/api/rewards", json={"title": "Tea", "cost": 5})
    assert boss.delete("/api/rewards").status_code == 204
    assert [r["person_id"] for r in board(api)["rewards"]] == [1]
