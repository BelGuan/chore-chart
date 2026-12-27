from datetime import datetime, timedelta, timezone

import pytest

from app import photos
from app.db import SessionLocal
from app.models import Photo

TODAY = datetime.now(timezone.utc).date()


def part(kind, body):
    return bytes([0xFF, kind]) + (len(body) + 2).to_bytes(2, "big") + body


def jpeg(picture=b"pixels"):
    return (
        b"\xff\xd8"
        + part(0xE0, b"JFIF\0")
        + part(0xE1, b"Exif\0\0GPS 0.0 0.0")
        + part(0xFE, b"a comment")
        + part(0xDA, b"scan")
        + picture
        + b"\xff\xd9"
    )


@pytest.fixture
def chore(boss):
    data = {"title": "Mop", "points": 15, "days": list(range(7)), "person_id": 1}
    return boss.post("/api/chores", json=data).json()


def url(chore, end, day=TODAY):
    return f"/api/chores/{chore['id']}/proof/{day}/{end}"


def upload(api, chore, data=None, day=TODAY):
    return api.put(url(chore, "photo", day), files={"photo": ("p.jpg", data or jpeg())})


def test_photo_then_send(api, chore):
    assert api.post(url(chore, "send")).status_code == 409  # no photo yet
    assert upload(api, chore).json()["status"] == "started"
    sent = api.post(url(chore, "send")).json()
    assert (sent["status"], sent["points"], sent["person_id"]) == ("waiting", 15, 1)

    # locked once sent
    assert upload(api, chore).status_code == 409
    assert api.post(url(chore, "send")).status_code == 409


def test_board_shows_that_week_and_the_one_before(api, chore):
    upload(api, chore)
    assert len(api.get(f"/api/board?start={TODAY}").json()["proofs"]) == 1
    next_week = TODAY + timedelta(days=7)
    assert len(api.get(f"/api/board?start={next_week}").json()["proofs"]) == 1
    later = TODAY + timedelta(days=8)
    assert api.get(f"/api/board?start={later}").json()["proofs"] == []


def test_location_is_removed(api, chore):
    name = upload(api, chore).json()["photo"]
    saved = api.get(f"/api/photos/{name}").content
    assert b"GPS" not in saved and b"comment" not in saved
    assert b"JFIF" in saved and b"pixels" in saved


def test_replacing_a_photo_deletes_the_old_one(api, chore):
    old = upload(api, chore).json()["photo"]
    new = upload(api, chore).json()["photo"]
    assert api.get(f"/api/photos/{old}").status_code == 404
    assert api.get(f"/api/photos/{new}").status_code == 200
    with SessionLocal() as db:
        assert db.query(Photo).count() == 1


@pytest.mark.parametrize("data", [b"<html>", b"\xff\xd8", b"\xff\xd8\xff\xe1\xff\xff"])
def test_rejects_files_that_are_not_photos(api, chore, data):
    assert upload(api, chore, data).status_code == 415


def test_rejects_huge_photos(api, chore):
    assert upload(api, chore, jpeg(b"x" * photos.MAX_BYTES)).status_code == 413


def test_only_on_the_day_it_is_due(api, boss, chore):
    assert upload(api, chore, day=TODAY - timedelta(days=7)).status_code == 409
    other_day = (TODAY.weekday() + 1) % 7
    changed = {"title": "Mop", "points": 15, "days": [other_day], "person_id": 1}
    boss.put(f"/api/chores/{chore['id']}", json=changed)
    assert upload(api, chore).status_code == 409


def test_photo_names_cannot_reach_other_files(api):
    assert api.get("/api/photos/..%5Ctest.db").status_code == 404
    assert api.get("/api/photos/nope.jpg").status_code == 404


def test_deleting_a_chore_keeps_its_proof(api, boss, chore):
    upload(api, chore)
    assert boss.delete(f"/api/chores/{chore['id']}").status_code == 204
    assert api.get(f"/api/board?start={TODAY}").json()["proofs"][0]["chore_id"] is None
