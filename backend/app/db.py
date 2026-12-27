"""Database connection. On your computer everything lives in one file, backend/chores.db.
Online, DATABASE_URL points to a Postgres database instead."""
import os
from pathlib import Path

from sqlalchemy import create_engine, event, make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

LOCAL = f"sqlite:///{Path(__file__).resolve().parent.parent / 'chores.db'}"


def connect_to(address: str):
    url = make_url(address.strip())
    if url.get_backend_name() == "sqlite":
        engine = create_engine(url, connect_args={"check_same_thread": False})
        # SQLite ignores foreign keys unless asked.
        first = "PRAGMA foreign_keys=ON"
    else:
        # Hosts write "postgresql://". This names the driver to use as well.
        url = url.set(drivername="postgresql+psycopg")
        options = {"prepare_threshold": None}  # shared connections can't keep these
        if url.host not in ("localhost", "127.0.0.1"):
            options["sslmode"] = "require"
        engine = create_engine(
            url,
            connect_args=options,
            pool_size=3,
            pool_pre_ping=True,  # reconnect if the host closed an idle connection
        )
        first = "SET TIME ZONE 'UTC'"  # times are stored in UTC

    @event.listens_for(engine, "connect")
    def _prepare(connection, _):
        cursor = connection.cursor()
        cursor.execute(first)
        cursor.close()
        connection.commit()

    return engine


engine = connect_to(os.environ.get("DATABASE_URL") or LOCAL)
ONLINE = engine.dialect.name != "sqlite"
SessionLocal = sessionmaker(engine)


class Base(DeclarativeBase):
    pass


def get_db():
    with SessionLocal() as db:
        yield db
