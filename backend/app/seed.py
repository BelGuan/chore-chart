"""A starter week, added only when the database is empty.

The names are placeholders. Change them in the app with "Edit people": real names
are saved in chores.db, which is not in git, so never type them in this file.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Chore, Person

# title, points, weekdays (Monday is 0)
STARTER = [
    ("Wash the dishes", 10, "0246"),
    ("Wipe the counters and stove", 10, "135"),
    ("Take out garbage and recycling", 10, "03"),
    ("Clean the bathroom", 40, "6"),
    ("Vacuum the floors", 25, "5"),
    ("Do the laundry", 20, "2"),
    ("Clear out the fridge", 20, "4"),
]


def seed(db: Session):
    if db.scalar(select(Person.id).limit(1)) is not None:
        return
    me = Person(name="Person 1")
    db.add_all([me, Person(name="Person 2", is_approver=True)])
    db.flush()
    for title, points, days in STARTER:
        db.add(Chore(title=title, points=points, days=days, person_id=me.id))
    db.commit()
