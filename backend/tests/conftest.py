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


@pytest.fixture
def api():
    Base.metadata.drop_all(engine)
    with TestClient(app) as client:
        yield client
