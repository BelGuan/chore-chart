"""Copies the chart on this computer to an empty online database: npm run move-online

It asks for the database address and doesn't save it. The chart here isn't changed.
"""
import sys
from getpass import getpass

from sqlalchemy import Integer, func, insert, inspect, select, text

from .db import LOCAL, Base, connect_to
from .models import Login, Person
from .upgrade import set_up


def move(source, target) -> dict[str, int]:
    """Everything or nothing: if any part fails, the online database stays empty."""
    set_up(target)
    copied = {}
    with source.connect() as here, target.begin() as there:
        if there.scalar(select(func.count()).select_from(Person)):
            raise ValueError("The online database already has a chart in it. Nothing was copied.")
        for table in Base.metadata.sorted_tables:
            if table is Login.__table__ or not inspect(source).has_table(table.name):
                continue  # everyone signs in again on the new site
            rows = [dict(row) for row in here.execute(select(table)).mappings()]
            if rows:
                there.execute(insert(table), rows)
            copied[table.name] = len(rows)
            if target.dialect.name == "postgresql" and isinstance(
                table.primary_key.columns[0].type, Integer
            ):
                # Rows arrived with their old numbers. New ones must start after them.
                there.execute(
                    text(
                        f"SELECT setval(pg_get_serial_sequence('{table.name}', 'id'), "
                        f"COALESCE(MAX(id), 1), MAX(id) IS NOT NULL) FROM {table.name}"
                    )
                )
    return copied


if __name__ == "__main__":
    print("Paste the database address (it stays hidden), then press Enter.")
    address = getpass("Address: ").strip()
    if "[YOUR-PASSWORD]" in address:
        sys.exit("Replace [YOUR-PASSWORD] in the address with the database password first.")
    try:
        target = connect_to(address)
        if target.dialect.name != "postgresql":
            sys.exit("That isn't a Postgres address. It should start with postgresql://")
        copied = move(connect_to(LOCAL), target)
    except ValueError as e:
        sys.exit(str(e))
    except Exception as e:  # never print the address, which holds the password
        sys.exit(f"That didn't work ({type(e).__name__}). Check the address and password.")
    print("Copied:", ", ".join(f"{count} {name}" for name, count in copied.items()))
