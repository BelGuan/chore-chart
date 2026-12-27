"""A starter week, added only when the database is empty.

The names are placeholders. Change them in the app with "Edit people": real names
are saved in chores.db, which is not in git, so never type them in this file.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Chore, Idea, Person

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


# Prices suit the starter week above, which is worth 195 points.
IDEAS = [
    ("Makes you a hot drink", 20),
    ("Lets you pick the movie", 25),
    ("Brings you a snack from the store", 40),
    ("Buys you a bubble tea or coffee", 60),
    ("Does one of your chores", 75),
    ("Makes you breakfast in bed", 90),
    ("Cooks your favourite dinner", 110),
    ("Buys you a takeout meal", 150),
    ("Does all your chores for a day", 200),
    ("Takes you out for a night", 300),
]


def add_starter_ideas(db: Session):
    """Adds the ideas above, skipping any already on the list."""
    listed = set(db.scalars(select(Idea.title)))
    db.add_all(Idea(title=title, cost=cost) for title, cost in IDEAS if title not in listed)
    db.commit()
