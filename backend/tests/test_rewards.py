from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.main import app

from .conftest import sign_in
from .test_approval import board, sent  # noqa: F401 (sent is a fixture)
from .test_proof import chore  # noqa: F401 (fixture)


@pytest.fixture
def rich(api, boss, sent):  # noqa: F811
    """Person 1 has 15 points."""
    assert boss.post(f"/api/proofs/{sent['id']}/approve").status_code == 200
    return api


@pytest.fixture
def meal(boss):
    return boss.post("/api/rewards", json={"title": "Buys a meal", "cost": 10}).json()


def redeem(client, reward, cost=None):
    return client.post(f"/api/rewards/{reward['id']}/redeem", json={"cost": cost or reward["cost"]})


def test_redeem_takes_points_then_given(rich, boss, meal):
    bought = redeem(rich, meal).json()
    assert (bought["buyer_id"], bought["giver_id"], bought["status"]) == (1, 2, "owed")
    assert board(rich)["balances"]["1"] == 5
    assert [p["id"] for p in board(boss)["owed"]] == [bought["id"]]
    assert redeem(rich, meal).status_code == 409  # 5 points left

    given = f"/api/purchases/{bought['id']}/given"
    assert rich.post(given).status_code == 403  # not the giver
    assert boss.post(given).status_code == 200
    assert boss.post(f"/api/purchases/{bought['id']}/cancelled").status_code == 409
    assert board(boss)["owed"] == []
    assert board(rich)["balances"]["1"] == 5
    history = rich.get("/api/history").json()
    assert [(h["kind"], h["points"]) for h in history] == [("reward", -10), ("chore", 15)]


def test_cancelling_gives_points_back(rich, boss, meal):
    bought = redeem(rich, meal).json()
    assert boss.post(f"/api/purchases/{bought['id']}/cancelled").status_code == 200
    assert board(rich)["balances"]["1"] == 15
    assert len(rich.get("/api/history").json()) == 1


def test_no_points_no_reward(api, meal):
    assert redeem(api, meal).status_code == 409


def test_only_the_offerer_changes_or_cannot_buy_it(rich, boss, meal):
    url = f"/api/rewards/{meal['id']}"
    assert rich.put(url, json={"title": "Free", "cost": 1}).status_code == 403
    assert rich.delete(url).status_code == 403
    assert redeem(boss, meal).status_code == 403
    assert boss.put(url, json={"title": "Meal", "cost": 12}).json()["cost"] == 12
    assert redeem(rich, meal, cost=10).status_code == 409  # saw the old price
    assert boss.post("/api/rewards", json={"title": "x", "cost": 0}).status_code == 422


def test_deleting_a_reward_keeps_what_is_owed(rich, boss, meal):
    redeem(rich, meal)
    assert boss.delete(f"/api/rewards/{meal['id']}").status_code == 204
    assert board(boss)["rewards"] == []
    assert board(boss)["owed"][0]["title"] == "Buys a meal"


def test_removing_the_giver_returns_points(rich, boss, meal):
    redeem(rich, meal)
    boss.post("/api/people", json={"name": "Person 3", "is_admin": True})
    other = TestClient(app)
    assert sign_in(other, 3).status_code == 204
    assert other.delete("/api/people/2").status_code == 204
    assert board(rich)["balances"]["1"] == 15
    assert board(rich)["rewards"] == [] == board(rich)["owed"]


def test_two_taps_at_once_spend_once(rich, meal):
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda _: redeem(rich, meal).status_code, range(8)))
    assert sorted(codes) == [201] + [409] * 7
    assert board(rich)["balances"]["1"] == 5
