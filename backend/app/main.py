from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete, func, inspect, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import auth, household, photos
from .auth import admin, signed_in
from .db import ONLINE, SessionLocal, engine, get_db
from .household import at_home
from .models import Chore, Idea, Login, Person, Proof, Purchase, Reward
from .schemas import (
    Board,
    ChoreIn,
    ChoreOut,
    HistoryRow,
    HouseholdCode,
    IdeaOut,
    IdeaPick,
    PersonIn,
    PersonOut,
    ProofOut,
    PurchaseOut,
    Redeem,
    RewardIn,
    RewardOut,
    SendBack,
    SignIn,
    SignInName,
)
from .schedule import LATE_DAYS, due_days, is_due
from .seed import add_starter_ideas, seed
from .upgrade import set_up, upgrade


@asynccontextmanager
async def lifespan(_):
    if ONLINE and len(household.current_code()) < household.MIN_LENGTH:
        raise RuntimeError(
            f"Set HOUSEHOLD_CODE to at least {household.MIN_LENGTH} characters before going online."
        )
    # Add the ideas once. If someone clears the list, it stays clear.
    first_time = not inspect(engine).has_table(Idea.__tablename__)
    set_up(engine)
    with SessionLocal() as db:
        seed(db)
        if first_time:
            add_starter_ideas(db)
    upgrade(engine)  # again, now that there are people: one has to be an admin
    yield


app = FastAPI(title="Chore chart", lifespan=lifespan, openapi_url=None)

# Everything on `api` needs the household code and you to be signed in.
api = APIRouter(prefix="/api", dependencies=[Depends(at_home), Depends(signed_in)])


@app.middleware("http")
async def headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Robots-Tag"] = "noindex"  # stay out of search results
    # Always check for a newer page. Files in /assets get a new name when they change.
    if not request.url.path.startswith("/assets/"):
        response.headers.setdefault("Cache-Control", "no-cache")
    return response


@app.get("/api/health")
def health():
    """Lets the host check that the site is up. Says nothing about who uses it."""
    return {"ok": True}


def find(db: Session, model, id: int):
    row = db.get(model, id)
    if row is None:
        raise HTTPException(404, f"That {model.__name__.lower()} no longer exists.")
    return row


# --- signing in -----------------------------------------------------------


def set_cookie(request: Request, response: Response, name: str, value: str, seconds: int):
    response.set_cookie(
        name,
        value,
        max_age=seconds,
        httponly=True,  # page scripts can't read it
        samesite="lax",
        secure=request.url.scheme == "https",
    )


@app.post("/api/household", status_code=204)
def enter_code(data: HouseholdCode, request: Request, response: Response):
    home = household.check(data.code)
    set_cookie(request, response, household.COOKIE, home, household.STAY)


@app.get("/api/signin", response_model=list[SignInName], dependencies=[Depends(at_home)])
def who_can_sign_in(db: Session = Depends(get_db)):
    return db.scalars(select(Person).order_by(Person.id)).all()


@app.post("/api/signin", status_code=204, dependencies=[Depends(at_home)])
def sign_in(data: SignIn, request: Request, response: Response, db: Session = Depends(get_db)):
    person = find(db, Person, data.person_id)
    if data.choosing != (not person.has_pin):
        raise HTTPException(409, "That name's PIN just changed. Reload and try again.")
    if data.choosing:
        auth.set_pin(person, data.pin)
    else:
        auth.check_pin(db, person, data.pin)
    token = auth.start_login(db, person)
    set_cookie(request, response, auth.COOKIE, token, auth.STAY_SIGNED_IN)


@app.post("/api/signout", status_code=204)
def sign_out(request: Request, response: Response, db: Session = Depends(get_db)):
    login = db.get(Login, auth.fingerprint(request.cookies.get(auth.COOKIE, "")))
    if login:
        db.delete(login)
        db.commit()
    response.delete_cookie(auth.COOKIE)


# --- the chart ------------------------------------------------------------


def get_balances(db: Session) -> dict[int, int]:
    """Points earned minus points spent, added up fresh each time so they can't drift."""
    earned = (
        select(Proof.person_id, func.sum(Proof.points))
        .where(Proof.status == "approved", Proof.person_id.is_not(None))
        .group_by(Proof.person_id)
    )
    spent = (
        select(Purchase.buyer_id, func.sum(Purchase.cost))
        .where(Purchase.status != "cancelled", Purchase.buyer_id.is_not(None))
        .group_by(Purchase.buyer_id)
    )
    balances = dict(db.execute(earned).tuples().all())
    for person_id, cost in db.execute(spent):
        balances[person_id] = balances.get(person_id, 0) - cost
    return balances


@api.get("/board", response_model=Board)
def board(start: date, db: Session = Depends(get_db), me: Person = Depends(signed_in)):
    """The week beginning on `start`, plus older proofs someone still has to act on."""
    week_before = start - timedelta(days=7)  # big chores can be finished late
    week = Proof.day.between(week_before, start + timedelta(days=6))
    chores = db.scalars(select(Chore).order_by(Chore.id)).all()
    for chore in chores:
        chore.due = due_days(chore, week_before, start + timedelta(days=45))
    unfinished = Proof.status.in_(["waiting", "returned"])
    return {
        "me": me.id,
        "balances": get_balances(db),
        "people": db.scalars(select(Person).order_by(Person.id)).all(),
        "chores": chores,
        "proofs": db.scalars(
            select(Proof).where(or_(week, unfinished)).order_by(Proof.day, Proof.id)
        ).all(),
        "rewards": db.scalars(select(Reward).order_by(Reward.cost, Reward.id)).all(),
        "ideas": db.scalars(select(Idea).order_by(Idea.cost, Idea.id)).all(),
        "owed": db.scalars(
            select(Purchase).where(Purchase.status == "owed").order_by(Purchase.id)
        ).all(),
    }


# --- chores ---------------------------------------------------------------


def write_chore(db: Session, chore: Chore, data: ChoreIn):
    if data.person_id is not None:
        find(db, Person, data.person_id)
    chore.title = data.title
    chore.points = data.points
    chore.repeat, chore.first_day = data.repeat, data.first_day
    chore.days = "".join(str(d) for d in data.days)
    chore.person_id = data.person_id
    db.add(chore)
    db.commit()
    return chore


# Everyone sees every chore, but only admins add, change or delete them.
@api.post(
    "/chores", response_model=ChoreOut, status_code=201, dependencies=[Depends(admin)]
)
def add_chore(data: ChoreIn, db: Session = Depends(get_db)):
    return write_chore(db, Chore(), data)


@api.put("/chores/{id}", response_model=ChoreOut, dependencies=[Depends(admin)])
def edit_chore(id: int, data: ChoreIn, db: Session = Depends(get_db)):
    return write_chore(db, find(db, Chore, id), data)


@api.delete("/chores/{id}", status_code=204, dependencies=[Depends(admin)])
def delete_chore(id: int, db: Session = Depends(get_db)):
    db.delete(find(db, Chore, id))
    db.commit()


# --- people ---------------------------------------------------------------


def keep_an_admin(db: Session, leaving: Person):
    others = select(Person.id).where(Person.is_admin, Person.id != leaving.id)
    if db.scalar(others.limit(1)) is None:
        raise HTTPException(409, "There has to be an admin. Make someone else one first.")


@api.post(
    "/people", response_model=PersonOut, status_code=201, dependencies=[Depends(admin)]
)
def add_person(data: PersonIn, db: Session = Depends(get_db)):
    person = Person(name=data.name, is_admin=data.is_admin)
    db.add(person)
    db.commit()
    return person


@api.put("/people/{id}", response_model=PersonOut)
def edit_person(
    id: int, data: PersonIn, db: Session = Depends(get_db), me: Person = Depends(signed_in)
):
    person = find(db, Person, id)
    only_my_name = id == me.id and data.is_admin == person.is_admin
    if not (me.is_admin or only_my_name):
        raise HTTPException(403, "Only an admin can do that.")
    if person.is_admin and not data.is_admin:
        keep_an_admin(db, person)
    person.name, person.is_admin = data.name, data.is_admin
    db.commit()
    return person


@api.delete("/people/{id}", status_code=204)
def delete_person(id: int, db: Session = Depends(get_db), me: Person = Depends(admin)):
    person = find(db, Person, id)
    if person.id == me.id:
        raise HTTPException(409, "You can't remove yourself.")
    if person.is_admin:
        keep_an_admin(db, person)
    # Nobody is left to give these, so return the points.
    db.execute(
        update(Purchase)
        .where(Purchase.giver_id == id, Purchase.status == "owed")
        .values(status="cancelled")
    )
    db.delete(person)  # their chores stay, open to anyone
    db.commit()


@api.delete("/people/{id}/pin", status_code=204, dependencies=[Depends(admin)])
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
    if not is_due(chore, day):
        raise HTTPException(409, "This chore isn't due that day.")
    # The phone says which day it is. Allow a day either way for time zones.
    days_late = (datetime.now(timezone.utc).date() - day).days
    if not -1 <= days_late <= LATE_DAYS[chore.repeat] + 1:
        raise HTTPException(409, "It's too early or too late to add a photo for that day.")
    proof = proof or Proof(chore_id=chore_id, day=day, status="started")
    proof.title, proof.points = chore.title, chore.points
    return proof


@api.put("/chores/{id}/proof/{day}/photo", response_model=ProofOut)
def add_photo(
    id: int,
    day: date,
    photo: UploadFile,
    db: Session = Depends(get_db),
    me: Person = Depends(signed_in),
):
    proof = open_proof(db, id, day, me)
    old, proof.photo = proof.photo, photos.save(db, photo)
    db.add(proof)
    if old:
        photos.remove(db, old)
    try:
        db.commit()  # the new photo, the old one's removal and the proof, all or nothing
    except IntegrityError:
        raise HTTPException(409, "Someone just added a photo here. Reload and try again.")
    return proof


@api.post("/chores/{id}/proof/{day}/send", response_model=ProofOut)
def send_proof(
    id: int, day: date, db: Session = Depends(get_db), me: Person = Depends(signed_in)
):
    proof = open_proof(db, id, day, me)
    if not proof.photo:
        raise HTTPException(409, "Add a photo first.")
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
def approve(id: int, db: Session = Depends(get_db), me: Person = Depends(admin)):
    return decide(db, id, me, "approved")


@api.post("/proofs/{id}/return", response_model=ProofOut)
def send_back(
    id: int, data: SendBack, db: Session = Depends(get_db), me: Person = Depends(admin)
):
    return decide(db, id, me, "returned", data.note)


# --- rewards --------------------------------------------------------------


def my_reward(db: Session, id: int, me: Person) -> Reward:
    reward = find(db, Reward, id)
    if reward.person_id != me.id:
        raise HTTPException(403, "Only the person offering this can change it.")
    return reward


@api.post("/rewards", response_model=RewardOut, status_code=201)
def offer_reward(
    data: RewardIn, db: Session = Depends(get_db), me: Person = Depends(signed_in)
):
    reward = Reward(title=data.title, cost=data.cost, person_id=me.id)
    db.add(reward)
    db.commit()
    return reward


@api.put("/rewards/{id}", response_model=RewardOut)
def edit_reward(
    id: int, data: RewardIn, db: Session = Depends(get_db), me: Person = Depends(signed_in)
):
    reward = my_reward(db, id, me)
    reward.title, reward.cost = data.title, data.cost
    db.commit()
    return reward


@api.delete("/rewards/{id}", status_code=204)
def delete_reward(id: int, db: Session = Depends(get_db), me: Person = Depends(signed_in)):
    db.delete(my_reward(db, id, me))
    db.commit()


@api.delete("/rewards", status_code=204)
def delete_my_rewards(db: Session = Depends(get_db), me: Person = Depends(signed_in)):
    db.execute(delete(Reward).where(Reward.person_id == me.id))
    db.commit()


@api.post("/rewards/{id}/redeem", response_model=PurchaseOut, status_code=201)
def redeem(
    id: int, data: Redeem, db: Session = Depends(get_db), me: Person = Depends(signed_in)
):
    # Writing first makes other purchases wait their turn, so two taps at the same
    # moment can't both spend the same points.
    db.execute(update(Person).where(Person.id == me.id).values(name=Person.name))
    reward = db.get(Reward, id, populate_existing=True)
    if reward is None:
        raise HTTPException(404, "That reward no longer exists.")
    if reward.person_id == me.id:
        raise HTTPException(403, "You can't redeem your own reward.")
    if reward.cost != data.cost:
        raise HTTPException(409, f"The price just changed to {reward.cost} points.")
    if get_balances(db).get(me.id, 0) < reward.cost:
        raise HTTPException(409, "You don't have enough points for that yet.")
    purchase = Purchase(
        title=reward.title,
        cost=reward.cost,
        buyer_id=me.id,
        giver_id=reward.person_id,
        status="owed",
        bought_at=datetime.now(timezone.utc),
    )
    db.add(purchase)
    db.commit()
    return purchase


# --- ideas: suggested rewards that belong to nobody yet -------------------


@api.post("/ideas", response_model=IdeaOut, status_code=201)
def suggest_idea(data: RewardIn, db: Session = Depends(get_db)):
    idea = Idea(title=data.title, cost=data.cost)
    db.add(idea)
    db.commit()
    return idea


@api.post("/ideas/starter", status_code=204)
def bring_back_starter_ideas(db: Session = Depends(get_db)):
    add_starter_ideas(db)


@api.post("/ideas/offer", status_code=204)
def offer_ideas(
    picks: list[IdeaPick], db: Session = Depends(get_db), me: Person = Depends(signed_in)
):
    """Turn ideas into rewards that I promise to give."""
    for pick in picks:
        # Deleting only at the price they saw means nobody promises more than they meant to.
        taken = db.execute(
            delete(Idea).where(Idea.id == pick.id, Idea.cost == pick.cost).returning(Idea.title)
        ).scalar_one_or_none()
        if taken is None:
            db.rollback()
            raise HTTPException(409, "The ideas just changed. Check the list and try again.")
        db.add(Reward(title=taken, cost=pick.cost, person_id=me.id))
    db.commit()


@api.put("/ideas/{id}", response_model=IdeaOut)
def edit_idea(id: int, data: RewardIn, db: Session = Depends(get_db)):
    idea = find(db, Idea, id)
    idea.title, idea.cost = data.title, data.cost
    db.commit()
    return idea


@api.delete("/ideas/{id}", status_code=204)
def delete_idea(id: int, db: Session = Depends(get_db)):
    db.delete(find(db, Idea, id))
    db.commit()


@api.delete("/ideas", status_code=204)
def delete_all_ideas(db: Session = Depends(get_db)):
    db.execute(delete(Idea))
    db.commit()


@api.post("/purchases/{id}/{result}", response_model=PurchaseOut)
def settle(
    id: int,
    result: Literal["given", "cancelled"],
    db: Session = Depends(get_db),
    me: Person = Depends(signed_in),
):
    purchase = find(db, Purchase, id)
    if purchase.giver_id != me.id:
        raise HTTPException(403, "Only the person giving this can do that.")
    if purchase.status != "owed":
        raise HTTPException(409, "This one is already settled.")
    purchase.status = result
    db.commit()
    return purchase


@api.get("/history", response_model=list[HistoryRow])
def history(db: Session = Depends(get_db)):
    """The latest 100 times points went up or down, newest first."""
    chores = select(Proof).where(Proof.status == "approved")
    bought = select(Purchase).where(Purchase.status != "cancelled")
    rows = [
        HistoryRow(
            kind="chore",
            id=p.id,
            title=p.title,
            points=p.points,
            person_id=p.person_id,
            other_id=p.decided_by_id,
            when=p.decided_at.replace(tzinfo=timezone.utc),
        )
        for p in db.scalars(chores.order_by(Proof.decided_at.desc()).limit(100))
    ] + [
        HistoryRow(
            kind="reward",
            id=p.id,
            title=p.title,
            points=-p.cost,
            person_id=p.buyer_id,
            other_id=p.giver_id,
            when=p.bought_at.replace(tzinfo=timezone.utc),
        )
        for p in db.scalars(bought.order_by(Purchase.bought_at.desc()).limit(100))
    ]
    return sorted(rows, key=lambda row: row.when, reverse=True)[:100]


@api.get("/photos/{name}")
def photo(name: str, db: Session = Depends(get_db)):
    return Response(
        photos.load(db, name),
        media_type="image/jpeg",
        headers={"Cache-Control": "private, max-age=31536000, immutable"},
    )


app.include_router(api)

# Online, this also serves the built pages. On your computer, Vite does.
PAGES = Path(__file__).resolve().parents[2] / "dist"
if PAGES.is_dir():
    app.mount("/", StaticFiles(directory=PAGES, html=True))
