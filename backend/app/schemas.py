"""The shapes of data the API accepts and returns."""
from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Weekday = Annotated[int, Field(ge=0, le=6)]


def _name(limit: int):
    return Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=limit)
    ]


class PersonIn(BaseModel):
    name: _name(40)
    is_approver: bool = False


class PersonOut(PersonIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    has_pin: bool


class SignInName(BaseModel):
    """All that someone who isn't signed in can see."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    has_pin: bool


class SignIn(BaseModel):
    person_id: int
    pin: str = Field(pattern=r"^[0-9]{4,8}$")
    choosing: bool = False  # true when setting a PIN for the first time


class ChoreIn(BaseModel):
    title: _name(80)
    points: int = Field(ge=1, le=500)
    days: list[Weekday] = Field(min_length=1)
    person_id: int | None = None

    @field_validator("days")
    @classmethod
    def tidy_days(cls, days):
        return sorted(set(days))


class ChoreOut(ChoreIn):
    model_config = ConfigDict(from_attributes=True)
    id: int

    @field_validator("days", mode="before")
    @classmethod
    def read_days(cls, days):
        # stored as "03", sent as [0, 3]
        return [int(d) for d in days] if isinstance(days, str) else days


class SendBack(BaseModel):
    note: _name(300)


class ProofOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    chore_id: int | None
    person_id: int | None
    day: date
    title: str
    points: int
    before: str | None
    after: str | None
    status: str
    note: str | None
    decided_by_id: int | None


class Board(BaseModel):
    me: int
    balances: dict[int, int]  # person id -> points
    people: list[PersonOut]
    chores: list[ChoreOut]
    proofs: list[ProofOut]
