"""Tests use a throwaway database, never the real one. Set TEST_DATABASE_URL to an empty
Postgres database to run them on that instead: everything in it is deleted."""
import os
import tempfile

folder = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", f"sqlite:///{folder}/test.db")
CODE = os.environ["HOUSEHOLD_CODE"] = "purple-kettle-42"

import pytest
from fastapi.testclient import TestClient

from app import household
from app.db import Base, engine
from app.main import app


def sign_in(client, person_id, pin="1234", choosing=True):
    client.post("/api/household", json={"code": CODE})
    body = {"person_id": person_id, "pin": pin, "choosing": choosing}
    return client.post("/api/signin", json=body)


@pytest.fixture
def stranger():
    """Someone who found the address but doesn't know the household code."""
    Base.metadata.drop_all(engine)
    household.wrong_tries.clear()
    with TestClient(app) as client:
        yield client


@pytest.fixture
def visitor(stranger):
    """Someone who typed the household code but has not signed in."""
    assert stranger.post("/api/household", json={"code": CODE}).status_code == 204
    return stranger


@pytest.fixture
def api(visitor):
    """Signed in as person 1, who isn't an admin."""
    assert sign_in(visitor, 1).status_code == 204
    return visitor


@pytest.fixture
def boss(api):
    """A second browser, signed in as person 2, the admin."""
    client = TestClient(app)
    assert sign_in(client, 2).status_code == 204
    return client
