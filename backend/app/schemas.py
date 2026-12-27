"""The shapes of data the API accepts and returns."""
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

Weekday = Annotated[int, Field(ge=0, le=6)]


def _name(limit: int):
    return Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=limit)
    ]


class PersonIn(BaseModel):
    name: _name(40)
    is_admin: bool = False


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


class HouseholdCode(BaseModel):
    code: str = Field(max_length=200)


class SignIn(BaseModel):
    person_id: int
    pin: str = Field(pattern=r"^[0-9]{4,8}$")
    choosing: bool = False  # true when setting a PIN for the first time


class ChoreIn(BaseModel):
    title: _name(80)
    points: int = Field(ge=1, le=500)
    repeat: Literal["weekly", "biweekly", "monthly"] = "weekly"
    days: list[Weekday] = []  # weekly
    first_day: date | None = None  # biweekly and monthly
    person_id: int | None = None

    @field_validator("days")
    @classmethod
    def tidy_days(cls, days):
        return sorted(set(days))

    @model_validator(mode="after")
    def check_repeat(self):
        """Weekly chores need weekdays, the others need a first date. Drop the unused one."""
        if self.repeat == "weekly":
            if not self.days:
                raise ValueError("Pick at least one day.")
            self.first_day = None
        else:
            if self.first_day is None:
                raise ValueError("Pick the first date.")
            self.days = []
        return self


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


class BoardChore(ChoreOut):
    due: list[date]  # from last week to about six weeks ahead


class ProofOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    chore_id: int | None
    person_id: int | None
    day: date
    title: str
    points: int
    photo: str | None
    status: str
    note: str | None
    decided_by_id: int | None


class RewardIn(BaseModel):
    title: _name(80)
    cost: int = Field(ge=1, le=10000)


class IdeaOut(RewardIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class IdeaPick(BaseModel):
    id: int
    cost: int  # the price on screen, in case it was just changed


class RewardOut(RewardIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    person_id: int


class Redeem(BaseModel):
    cost: int  # the price on screen, in case it was just changed


class PurchaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    cost: int
    buyer_id: int | None
    giver_id: int | None
    status: str


class HistoryRow(BaseModel):
    """Points going up (a chore) or down (a reward)."""

    kind: str  # "chore" or "reward"
    id: int
    title: str
    points: int
    person_id: int | None
    other_id: int | None  # who approved the chore, or who gives the reward
    when: datetime


class Board(BaseModel):
    me: int
    balances: dict[int, int]  # person id -> points
    people: list[PersonOut]
    chores: list[BoardChore]
    proofs: list[ProofOut]
    rewards: list[RewardOut]
    ideas: list[IdeaOut]
    owed: list[PurchaseOut]
