"""Database connection. Everything lives in one file: backend/chores.db"""
import os
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DEFAULT = f"sqlite:///{Path(__file__).resolve().parent.parent / 'chores.db'}"
engine = create_engine(
    os.environ.get("DATABASE_URL", DEFAULT), connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(engine)


@event.listens_for(engine, "connect")
def _enforce_foreign_keys(connection, _):
    # SQLite ignores foreign keys unless asked.
    connection.execute("PRAGMA foreign_keys=ON")


class Base(DeclarativeBase):
    pass


def get_db():
    with SessionLocal() as db:
        yield db
