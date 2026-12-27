from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import auth, photos
from .auth import approver, signed_in
from .db import Base, SessionLocal, engine, get_db
from .models import Chore, Login, Person, Proof
from .schemas import (
    Board,
    ChoreIn,
    ChoreOut,
    PersonIn,
    PersonOut,
    ProofOut,
    SendBack,
    SignIn,
    SignInName,
)
from .seed import seed
from .upgrade import upgrade


@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    upgrade(engine)
    yield


app = FastAPI(title="Chore chart", lifespan=lifespan)

# Everything on `api` needs you to be signed in. Only the sign-in routes don't.
api = APIRouter(prefix="/api", dependencies=[Depends(signed_in)])


def find(db: Session, model, id: int):
    row = db.get(model, id)
    if row is None:
        raise HTTPException(404, f"That {model.__name__.lower()} no longer exists.")
    return row


# --- signing in -----------------------------------------------------------


@app.get("/api/signin", response_model=list[SignInName])
def who_can_sign_in(db: Session = Depends(get_db)):
    return db.scalars(select(Person).order_by(Person.id)).all()


@app.post("/api/signin", status_code=204)
def sign_in(data: SignIn, request: Request, response: Response, db: Session = Depends(get_db)):
    person = find(db, Person, data.person_id)
    if data.choosing != (not person.has_pin):
        raise HTTPException(409, "That name's PIN just changed. Reload and try again.")
    if data.choosing:
        auth.set_pin(person, data.pin)
    else:
        auth.check_pin(db, person, data.pin)
    response.set_cookie(
        auth.COOKIE,
        auth.start_login(db, person),
        max_age=auth.STAY_SIGNED_IN,
        httponly=True,  # page scripts can't read it
        samesite="lax",
        secure=request.url.scheme == "https",
    )


@app.post("/api/signout", status_code=204)
def sign_out(request: Request, response: Response, db: Session = Depends(get_db)):
    login = db.get(Login, auth.fingerprint(request.cookies.get(auth.COOKIE, "")))
    if login:
        db.delete(login)
        db.commit()
    response.delete_cookie(auth.COOKIE)


# --- the chart ------------------------------------------------------------


@api.get("/board", response_model=Board)
def board(start: date, db: Session = Depends(get_db), me: Person = Depends(signed_in)):
    """The week beginning on `start`, plus older proofs someone still has to act on."""
    week = Proof.day.between(start, start + timedelta(days=6))
    unfinished = Proof.status.in_(["waiting", "returned"])
    # Points are added up from approved proofs each time, so they can't drift.
    earned = (
        select(Proof.person_id, func.sum(Proof.points))
        .where(Proof.status == "approved", Proof.person_id.is_not(None))
        .group_by(Proof.person_id)
    )
    return {
        "me": me.id,
        "balances": dict(db.execute(earned).tuples().all()),
        "people": db.scalars(select(Person).order_by(Person.id)).all(),
        "chores": db.scalars(select(Chore).order_by(Chore.id)).all(),
        "proofs": db.scalars(
            select(Proof).where(or_(week, unfinished)).order_by(Proof.day, Proof.id)
        ).all(),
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


@api.post("/chores", response_model=ChoreOut, status_code=201)
def add_chore(data: ChoreIn, db: Session = Depends(get_db)):
    return write_chore(db, Chore(), data)


@api.put("/chores/{id}", response_model=ChoreOut)
def edit_chore(id: int, data: ChoreIn, db: Session = Depends(get_db)):
    return write_chore(db, find(db, Chore, id), data)


@api.delete("/chores/{id}", status_code=204)
def delete_chore(id: int, db: Session = Depends(get_db)):
    db.delete(find(db, Chore, id))
    db.commit()


# --- people ---------------------------------------------------------------


def keep_an_approver(db: Session, leaving: Person):
    others = select(Person.id).where(Person.is_approver, Person.id != leaving.id)
    if db.scalar(others.limit(1)) is None:
        raise HTTPException(409, "Someone has to approve. Pick another approver first.")


@api.post("/people", response_model=PersonOut, status_code=201)
def add_person(data: PersonIn, db: Session = Depends(get_db)):
    person = Person(name=data.name, is_approver=data.is_approver)
    db.add(person)
    db.commit()
    return person


@api.put("/people/{id}", response_model=PersonOut)
def edit_person(id: int, data: PersonIn, db: Session = Depends(get_db)):
    person = find(db, Person, id)
    if person.is_approver and not data.is_approver:
        keep_an_approver(db, person)
    person.name, person.is_approver = data.name, data.is_approver
    db.commit()
    return person


@api.delete("/people/{id}", status_code=204)
def delete_person(id: int, db: Session = Depends(get_db), me: Person = Depends(signed_in)):
    person = find(db, Person, id)
    if person.id == me.id:
        raise HTTPException(409, "You can't remove yourself.")
    if person.is_approver:
        keep_an_approver(db, person)
    db.delete(person)  # their chores stay, open to anyone
    db.commit()


@api.delete("/people/{id}/pin", status_code=204, dependencies=[Depends(approver)])
def reset_pin(id: int, db: Session = Depends(get_db)):
    auth.clear_pin(db, find(db, Person, id))


# --- photo proof ----------------------------------------------------------


def open_proof(db: Session, chore_id: int, day: date, me: Person) -> Proof:
    """The proof for this chore and day if `me` can still change it, or a new one."""
    chore = find(db, Chore, chore_id)
    proof = db.scalar(select(Proof).where(Proof.chore_id == chore_id, Proof.day == day))
    if proof and proof.status == "returned":  # can be fixed later than the due day
        if proof.person_id != me.id:
            raise HTTPException(403, "Only the person who sent this can fix it.")
        return proof
    if proof and proof.status != "started":
        raise HTTPException(409, "This one is already sent in.")
    # The phone says which day it is. Allow a day either way for time zones.
    if abs((day - datetime.now(timezone.utc).date()).days) > 1:
        raise HTTPException(409, "You can only add photos on the day a chore is due.")
    if str(day.weekday()) not in chore.days:
        raise HTTPException(409, "This chore isn't due that day.")
    proof = proof or Proof(chore_id=chore_id, day=day, status="started")
    proof.title, proof.points = chore.title, chore.points
    return proof


# "before" and "after" are saved one at a time: the cleaning happens in between.
@api.put("/chores/{id}/proof/{day}/{slot}", response_model=ProofOut)
def add_photo(
    id: int,
    day: date,
    slot: Literal["before", "after"],
    photo: UploadFile,
    db: Session = Depends(get_db),
    me: Person = Depends(signed_in),
):
    proof = open_proof(db, id, day, me)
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


@api.post("/chores/{id}/proof/{day}/send", response_model=ProofOut)
def send_proof(
    id: int, day: date, db: Session = Depends(get_db), me: Person = Depends(signed_in)
):
    proof = open_proof(db, id, day, me)
    if not (proof.before and proof.after):
        raise HTTPException(409, "Add both photos first.")
    proof.person_id = me.id  # whoever is signed in did it, and earns the points
    proof.status = "waiting"
    db.commit()
    return proof


# --- approval -------------------------------------------------------------


def decide(db: Session, id: int, me: Person, status: str, note: str | None = None):
    proof = find(db, Proof, id)
    if proof.status != "waiting":
        raise HTTPException(409, "This one was already checked.")
    if proof.person_id == me.id:
        raise HTTPException(403, "You can't approve your own chores.")
    proof.status, proof.note = status, note
    proof.decided_by_id, proof.decided_at = me.id, datetime.now(timezone.utc)
    db.commit()
    return proof


@api.post("/proofs/{id}/approve", response_model=ProofOut)
def approve(id: int, db: Session = Depends(get_db), me: Person = Depends(approver)):
    return decide(db, id, me, "approved")


@api.post("/proofs/{id}/return", response_model=ProofOut)
def send_back(
    id: int, data: SendBack, db: Session = Depends(get_db), me: Person = Depends(approver)
):
    return decide(db, id, me, "returned", data.note)


@api.get("/history", response_model=list[ProofOut])
def history(db: Session = Depends(get_db)):
    """The latest 100 chores that earned points, newest first."""
    approved = select(Proof).where(Proof.status == "approved")
    return db.scalars(approved.order_by(Proof.decided_at.desc()).limit(100)).all()


@api.get("/photos/{name}")
def photo(name: str):
    return FileResponse(
        photos.path_of(name),
        media_type="image/jpeg",
        headers={"Cache-Control": "private, max-age=31536000, immutable"},
    )


app.include_router(api)
