"""The household code: typed once on each device, before any names are shown.

It's set with HOUSEHOLD_CODE where the site is hosted, never in git. Changing it makes every
device ask again. With no code set, as on your own computer, this step is skipped.
"""
import hashlib
import hmac
import os
import time

from fastapi import Cookie, HTTPException

COOKIE = "chore_home"
STAY = 365 * 24 * 3600  # seconds
MIN_LENGTH = 10
MAX_WRONG = 20
WINDOW = 10 * 60  # seconds

wrong_tries: list[float] = []  # when recent wrong codes were typed, by anyone


def tidy(code: str) -> str:
    # Phones like to add capitals and spaces.
    return "".join(code.split()).lower()


def current_code() -> str:
    return tidy(os.environ.get("HOUSEHOLD_CODE", ""))


def pass_for(code: str) -> str:
    """What a device keeps to show it knows the code."""
    return hashlib.scrypt(code.encode(), salt=b"chore-chart household", n=2**14, r=8, p=1).hex()


_passes: dict[str, str] = {}  # working one out is slow on purpose, so do it once


def current_pass() -> str:
    code = current_code()
    if code not in _passes:
        _passes[code] = pass_for(code)
    return _passes[code]


def check(code: str) -> str:
    now = time.time()
    wrong_tries[:] = [t for t in wrong_tries if t > now - WINDOW]
    if len(wrong_tries) >= MAX_WRONG:
        raise HTTPException(429, "Too many wrong codes. Try again in 10 minutes.")
    if not hmac.compare_digest(tidy(code).encode(), current_code().encode()):
        wrong_tries.append(now)
        raise HTTPException(403, "That code isn't right.")
    return current_pass()


def at_home(home: str | None = Cookie(None, alias=COOKIE)):
    """Lets a request through only from a device that knows the code."""
    if not current_code():
        return
    if not hmac.compare_digest((home or "").encode(), current_pass().encode()):
        raise HTTPException(401, "Type the household code first.")
