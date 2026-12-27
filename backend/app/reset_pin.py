"""For when the only approver forgets their PIN: npm run reset-pin -- "Name" """
import sys

from sqlalchemy import select

from .auth import clear_pin
from .db import SessionLocal
from .models import Person

with SessionLocal() as db:
    name = " ".join(sys.argv[1:])
    person = db.scalar(select(Person).where(Person.name == name))
    if person is None:
        sys.exit(f'No one is called "{name}" on the chart.')
    clear_pin(db, person)
    print(f"Done. {person.name} can choose a new PIN on the sign-in page.")
