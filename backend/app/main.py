from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import photos
from .db import Base, SessionLocal, engine, get_db
from .models import Chore, Person, Proof
from .schemas import Board, ChoreIn, ChoreOut, PersonIn, PersonOut, ProofOut, ProofSend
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
def board(start: date, db: Session = Depends(get_db)):
    """Everything on the chart for the week beginning on `start`."""
    week = Proof.day.between(start, start + timedelta(days=6))
    return {
        "people": db.scalars(select(Person).order_by(Person.id)).all(),
        "chores": db.scalars(select(Chore).order_by(Chore.id)).all(),
        "proofs": db.scalars(select(Proof).where(week)).all(),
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


# --- photo proof ----------------------------------------------------------


def open_proof(db: Session, chore_id: int, day: date) -> Proof:
    """The unsent proof for this chore and day, or a new one."""
    chore = find(db, Chore, chore_id)
    # The phone says which day it is. Allow a day either way for time zones.
    if abs((day - datetime.now(timezone.utc).date()).days) > 1:
        raise HTTPException(409, "You can only add photos on the day a chore is due.")
    if str(day.weekday()) not in chore.days:
        raise HTTPException(409, "This chore isn't due that day.")
    proof = db.scalar(select(Proof).where(Proof.chore_id == chore_id, Proof.day == day))
    if proof is None:
        proof = Proof(chore_id=chore_id, day=day, status="started")
    elif proof.status != "started":
        raise HTTPException(409, "This one is already sent in.")
    proof.title, proof.points = chore.title, chore.points
    return proof


# "before" and "after" are saved one at a time: the cleaning happens in between.
@app.put("/api/chores/{id}/proof/{day}/{slot}", response_model=ProofOut)
def add_photo(
    id: int,
    day: date,
    slot: Literal["before", "after"],
    photo: UploadFile,
    db: Session = Depends(get_db),
):
    proof = open_proof(db, id, day)
    old, new = getattr(proof, slot), photos.save(photo)
    setattr(proof, slot, new)
    db.add(proof)
    try:
        db.commit()
    except IntegrityError:
        photos.remove(new)
        raise HTTPException(409, "Someone just added a photo here. Reload and try again.")
    photos.remove(old)
    return proof


@app.post("/api/chores/{id}/proof/{day}/send", response_model=ProofOut)
def send_proof(id: int, day: date, data: ProofSend, db: Session = Depends(get_db)):
    proof = open_proof(db, id, day)
    if not (proof.before and proof.after):
        raise HTTPException(409, "Add both photos first.")
    proof.person_id = find(db, Person, data.person_id).id
    proof.status = "waiting"
    db.commit()
    return proof


@app.get("/api/photos/{name}")
def photo(name: str):
    return FileResponse(
        photos.path_of(name),
        media_type="image/jpeg",
        headers={"Cache-Control": "private, max-age=31536000, immutable"},
    )
