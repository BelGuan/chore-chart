from datetime import datetime, timedelta, timezone

import pytest

from app import photos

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
def chore(api):
    data = {"title": "Mop", "points": 15, "days": list(range(7))}
    return api.post("/api/chores", json=data).json()


def url(chore, end, day=TODAY):
    return f"/api/chores/{chore['id']}/proof/{day}/{end}"


def upload(api, chore, slot, data=None, day=TODAY):
    return api.put(url(chore, slot, day), files={"photo": ("p.jpg", data or jpeg())})


def person(api):
    return api.get(f"/api/board?start={TODAY}").json()["people"][0]["id"]


def test_before_then_after_then_send(api, chore):
    first = upload(api, chore, "before").json()
    assert (first["status"], first["after"]) == ("started", None)
    me = {"person_id": person(api)}
    assert api.post(url(chore, "send"), json=me).status_code == 409  # no after yet

    upload(api, chore, "after")
    assert api.post(url(chore, "send"), json={"person_id": 999}).status_code == 404
    sent = api.post(url(chore, "send"), json=me).json()
    assert (sent["status"], sent["points"]) == ("waiting", 15)

    # locked once sent
    assert upload(api, chore, "after").status_code == 409
    assert api.post(url(chore, "send"), json=me).status_code == 409


def test_board_shows_only_that_weeks_proofs(api, chore):
    upload(api, chore, "before")
    assert len(api.get(f"/api/board?start={TODAY}").json()["proofs"]) == 1
    later = TODAY + timedelta(days=1)
    assert api.get(f"/api/board?start={later}").json()["proofs"] == []


def test_location_is_removed(api, chore):
    name = upload(api, chore, "before").json()["before"]
    saved = api.get(f"/api/photos/{name}").content
    assert b"GPS" not in saved and b"comment" not in saved
    assert b"JFIF" in saved and b"pixels" in saved


def test_replacing_a_photo_deletes_the_old_file(api, chore):
    old = upload(api, chore, "before").json()["before"]
    new = upload(api, chore, "before").json()["before"]
    assert not (photos.FOLDER / old).exists()
    assert (photos.FOLDER / new).exists()


@pytest.mark.parametrize("data", [b"<html>", b"\xff\xd8", b"\xff\xd8\xff\xe1\xff\xff"])
def test_rejects_files_that_are_not_photos(api, chore, data):
    assert upload(api, chore, "before", data).status_code == 415


def test_rejects_huge_photos(api, chore):
    assert upload(api, chore, "before", jpeg(b"x" * photos.MAX_BYTES)).status_code == 413


def test_only_on_the_day_it_is_due(api, chore):
    assert upload(api, chore, "before", day=TODAY - timedelta(days=7)).status_code == 409
    other_day = (TODAY.weekday() + 1) % 7
    changed = {"title": "Mop", "points": 15, "days": [other_day]}
    api.put(f"/api/chores/{chore['id']}", json=changed)
    assert upload(api, chore, "before").status_code == 409


def test_photo_names_cannot_reach_other_files(api):
    assert api.get("/api/photos/..%5Ctest.db").status_code == 404
    assert api.get("/api/photos/nope.jpg").status_code == 404


def test_deleting_a_chore_keeps_its_proof(api, chore):
    upload(api, chore, "before")
    assert api.delete(f"/api/chores/{chore['id']}").status_code == 204
    assert api.get(f"/api/board?start={TODAY}").json()["proofs"][0]["chore_id"] is None
