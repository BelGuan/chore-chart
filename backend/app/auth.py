"""Signing in: pick your name, type your PIN. The first time, you choose the PIN."""
import hashlib
import hmac
import secrets
import time

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy import delete
from sqlalchemy.orm import Session

from .db import get_db
from .models import Login, Person

COOKIE = "chore_login"
STAY_SIGNED_IN = 90 * 24 * 3600  # seconds
MAX_TRIES = 5
LOCK_SECONDS = 5 * 60


def scramble(pin: str, salt: str) -> str:
    return hashlib.scrypt(pin.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


def set_pin(person: Person, pin: str):
    salt = secrets.token_hex(16)
    person.pin_hash = f"{salt}:{scramble(pin, salt)}"


def check_pin(db: Session, person: Person, pin: str):
    """A 4-digit PIN is easy to guess by trying them all, so lock after a few misses."""
    if person.locked_until > time.time():
        raise HTTPException(429, "Too many wrong PINs. Try again in 5 minutes.")
    salt, expected = person.pin_hash.split(":")
    if hmac.compare_digest(scramble(pin, salt), expected):
        person.wrong_pins = 0
        return
    person.wrong_pins += 1
    if person.wrong_pins >= MAX_TRIES:
        person.wrong_pins = 0
        person.locked_until = time.time() + LOCK_SECONDS
    db.commit()
    raise HTTPException(403, "That PIN isn't right.")


def fingerprint(token: str) -> str:
    # Only this is stored, so the database alone can't be used to sign in.
    return hashlib.sha256(token.encode()).hexdigest()


def start_login(db: Session, person: Person) -> str:
    token = secrets.token_urlsafe(32)
    db.execute(delete(Login).where(Login.expires < time.time()))
    db.add(
        Login(
            fingerprint=fingerprint(token),
            person_id=person.id,
            expires=time.time() + STAY_SIGNED_IN,
        )
    )
    db.commit()
    return token


def clear_pin(db: Session, person: Person):
    """Forget the PIN and sign them out everywhere. They choose a new one next time."""
    person.pin_hash = None
    person.wrong_pins, person.locked_until = 0, 0
    db.execute(delete(Login).where(Login.person_id == person.id))
    db.commit()


def signed_in(
    db: Session = Depends(get_db), token: str | None = Cookie(None, alias=COOKIE)
) -> Person:
    login = db.get(Login, fingerprint(token)) if token else None
    if login is None or login.expires < time.time():
        raise HTTPException(401, "Please sign in.")
    return db.get(Person, login.person_id)


def approver(me: Person = Depends(signed_in)) -> Person:
    if not me.is_approver:
        raise HTTPException(403, "Only an approver can do that.")
    return me
