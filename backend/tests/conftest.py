"""Tests use a throwaway database and photo folder, never the real ones."""
import os
import tempfile

folder = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{folder}/test.db"
os.environ["UPLOAD_DIR"] = f"{folder}/uploads"

import pytest
from fastapi.testclient import TestClient

from app.db import Base, engine
from app.main import app


def sign_in(client, person_id, pin="1234", choosing=True):
    body = {"person_id": person_id, "pin": pin, "choosing": choosing}
    return client.post("/api/signin", json=body)


@pytest.fixture
def visitor():
    """Someone who has not signed in."""
    Base.metadata.drop_all(engine)
    with TestClient(app) as client:
        yield client


@pytest.fixture
def api(visitor):
    """Signed in as person 1, who can't approve."""
    assert sign_in(visitor, 1).status_code == 204
    return visitor


@pytest.fixture
def boss(api):
    """A second browser, signed in as person 2, the approver."""
    client = TestClient(app)
    assert sign_in(client, 2).status_code == 204
    return client
