from datetime import date, timedelta

import pytest

from app.models import Chore
from app.schedule import due_days

from .test_approval import board
from .test_proof import TODAY, upload

YEAR = (date(2027, 1, 1), date(2027, 12, 31))


def test_every_two_weeks_from_the_first_date():
    chore = Chore(repeat="biweekly", days="", first_day=date(2027, 1, 9))
    assert due_days(chore, date(2027, 1, 1), date(2027, 2, 10)) == [
        date(2027, 1, 9),
        date(2027, 1, 23),
        date(2027, 2, 6),
    ]


def test_every_month_on_the_same_date():
    chore = Chore(repeat="monthly", days="", first_day=date(2027, 3, 15))
    days = due_days(chore, *YEAR)
    assert days[0] == date(2027, 3, 15) and len(days) == 10
    assert {d.day for d in days} == {15}


def test_the_31st_uses_the_last_day_of_short_months():
    chore = Chore(repeat="monthly", days="", first_day=date(2027, 1, 31))
    days = due_days(chore, *YEAR)
    assert len(days) == 12
    assert days[1] == date(2027, 2, 28) and days[3] == date(2027, 4, 30)


def big(first_day, repeat="monthly", **changes):
    chore = {"title": "Oven", "points": 60, "person_id": 1, "repeat": repeat}
    return chore | {"first_day": str(first_day)} | changes


@pytest.mark.parametrize(
    "bad", [{"repeat": "weekly"}, {"first_day": None}, {"repeat": "yearly"}]
)
def test_rejects_unfinished_schedules(boss, bad):
    assert boss.post("/api/chores", json=big(TODAY) | bad).status_code == 422


def test_board_lists_due_days(api, boss):
    boss.post("/api/chores", json=big(TODAY, "biweekly"))
    due = board(api)["chores"][-1]["due"]
    assert due[:2] == [str(TODAY), str(TODAY + timedelta(days=14))]


@pytest.mark.parametrize("repeat", ["biweekly", "monthly"])
def test_big_chores_can_be_finished_a_few_days_late(api, boss, repeat):
    for days_ago, expected in ((5, 200), (9, 409)):
        first = TODAY - timedelta(days=days_ago)
        chore = boss.post("/api/chores", json=big(first, repeat)).json()
        assert upload(api, chore, day=first).status_code == expected


def test_weekly_chores_cannot_be_late(api, boss):
    data = {"title": "Mop", "points": 5, "person_id": 1, "days": list(range(7))}
    chore = boss.post("/api/chores", json=data).json()
    assert upload(api, chore, day=TODAY - timedelta(days=3)).status_code == 409


def test_switching_back_to_weekly(boss):
    chore = boss.post("/api/chores", json=big(TODAY)).json()
    data = big(TODAY, "weekly", days=[2])
    changed = boss.put(f"/api/chores/{chore['id']}", json=data).json()
    assert (changed["days"], changed["first_day"]) == ([2], None)
