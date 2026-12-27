"""Gets a database ready: makes missing tables, and adds columns that newer versions need."""
from sqlalchemy import inspect, text

from .db import Base

NEW_COLUMNS = {
    "people": {
        "pin_hash": "VARCHAR(200)",
        "is_approver": "BOOLEAN NOT NULL DEFAULT false",
        "wrong_pins": "INTEGER NOT NULL DEFAULT 0",
        "locked_until": "FLOAT NOT NULL DEFAULT 0",
    },
    "chores": {
        "repeat": "VARCHAR(10) NOT NULL DEFAULT 'weekly'",
        "first_day": "DATE",
    },
    "proofs": {
        "note": "VARCHAR(300)",
        "decided_by_id": "INTEGER REFERENCES people (id) ON DELETE SET NULL",
        "decided_at": "TIMESTAMP",
    },
}


def set_up(engine):
    Base.metadata.create_all(engine)
    upgrade(engine)
    if engine.dialect.name == "postgresql":
        # Supabase can also serve tables straight to the internet. This shuts that door:
        # only this site's own database login can read them.
        with engine.begin() as db:
            for table in Base.metadata.sorted_tables:
                db.execute(text(f"ALTER TABLE {table.name} ENABLE ROW LEVEL SECURITY"))


def upgrade(engine):
    tables = inspect(engine)
    with engine.begin() as db:
        for table, columns in NEW_COLUMNS.items():
            existing = {c["name"] for c in tables.get_columns(table)}
            for name, kind in columns.items():
                if name not in existing:
                    db.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {kind}"))
        # There has to be an admin. Default to the second person on the list.
        db.execute(
            text(
                "UPDATE people SET is_approver = true "
                "WHERE id = (SELECT id FROM people ORDER BY id LIMIT 1 OFFSET 1) "
                "AND NOT EXISTS (SELECT 1 FROM people WHERE is_approver)"
            )
        )
