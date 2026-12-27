from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import Base, SessionLocal, engine, get_db
from .models import Chore, Person
from .schemas import Board, ChoreIn, ChoreOut, PersonIn, PersonOut
from .seed import seed


@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(title="Chore chart", lifespan=lifespan)


def find(db: Session, model, id: int):
    row = db.get(model, id)
    if row is None:
        raise HTTPException(404, f"That {model.__name__.lower()} no longer exists.")
    return row


@app.get("/api/board", response_model=Board)
def board(db: Session = Depends(get_db)):
    return {
        "people": db.scalars(select(Person).order_by(Person.id)).all(),
        "chores": db.scalars(select(Chore).order_by(Chore.id)).all(),
    }


# --- chores ---------------------------------------------------------------


def write_chore(db: Session, chore: Chore, data: ChoreIn):
    if data.person_id is not None:
        find(db, Person, data.person_id)
    chore.title = data.title
    chore.points = data.points
    chore.days = "".join(str(d) for d in data.days)
    chore.person_id = data.person_id
    db.add(chore)
    db.commit()
    return chore


@app.post("/api/chores", response_model=ChoreOut, status_code=201)
def add_chore(data: ChoreIn, db: Session = Depends(get_db)):
    return write_chore(db, Chore(), data)


@app.put("/api/chores/{id}", response_model=ChoreOut)
def edit_chore(id: int, data: ChoreIn, db: Session = Depends(get_db)):
    return write_chore(db, find(db, Chore, id), data)


@app.delete("/api/chores/{id}", status_code=204)
def delete_chore(id: int, db: Session = Depends(get_db)):
    db.delete(find(db, Chore, id))
    db.commit()


# --- people ---------------------------------------------------------------


@app.post("/api/people", response_model=PersonOut, status_code=201)
def add_person(data: PersonIn, db: Session = Depends(get_db)):
    person = Person(name=data.name)
    db.add(person)
    db.commit()
    return person


@app.put("/api/people/{id}", response_model=PersonOut)
def rename_person(id: int, data: PersonIn, db: Session = Depends(get_db)):
    person = find(db, Person, id)
    person.name = data.name
    db.commit()
    return person


@app.delete("/api/people/{id}", status_code=204)
def delete_person(id: int, db: Session = Depends(get_db)):
    person = find(db, Person, id)
    if len(db.scalars(select(Person.id)).all()) == 1:
        raise HTTPException(409, "Keep at least one person on the chart.")
    db.delete(person)  # their chores stay, open to anyone
    db.commit()
