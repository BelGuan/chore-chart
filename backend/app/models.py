from datetime import date, datetime

from sqlalchemy import ForeignKey, LargeBinary, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Person(Base):
    __tablename__ = "people"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40))
    # Admins approve photos, give chores to other people and manage who is on the chart.
    # (The column kept its first name, from when approving was all they did.)
    is_admin: Mapped[bool] = mapped_column("is_approver", default=False)
    # Scrambled, never the PIN itself. Empty until they first sign in.
    pin_hash: Mapped[str | None] = mapped_column(String(200))
    wrong_pins: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[float] = mapped_column(default=0)

    @property
    def has_pin(self) -> bool:
        return self.pin_hash is not None


class Login(Base):
    """One signed-in browser."""

    __tablename__ = "logins"

    fingerprint: Mapped[str] = mapped_column(String(64), primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id", ondelete="CASCADE"))
    expires: Mapped[float]


class Chore(Base):
    __tablename__ = "chores"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(80))
    points: Mapped[int]
    # "weekly", "biweekly" (every 2 weeks) or "monthly"
    repeat: Mapped[str] = mapped_column(String(10), default="weekly")
    # Weekly only: the weekdays, as digits. Monday is 0, so "03" = Monday and Thursday.
    days: Mapped[str] = mapped_column(String(7))
    # Biweekly and monthly only: the first time it's due. It repeats from there.
    first_day: Mapped[date | None]
    # Empty means anyone can do it.
    person_id: Mapped[int | None] = mapped_column(
        ForeignKey("people.id", ondelete="SET NULL")
    )


class Proof(Base):
    """A photo of the result, for one chore on one day."""

    __tablename__ = "proofs"
    __table_args__ = (UniqueConstraint("chore_id", "day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # A proof outlives its chore and its person, so earned points stay explained.
    chore_id: Mapped[int | None] = mapped_column(ForeignKey("chores.id", ondelete="SET NULL"))
    person_id: Mapped[int | None] = mapped_column(ForeignKey("people.id", ondelete="SET NULL"))
    day: Mapped[date]
    # Copied from the chore, so later edits don't change what was agreed.
    title: Mapped[str] = mapped_column(String(80))
    points: Mapped[int]
    # Its name in the photos table. (The column kept its first name, from when
    # there was a "before" photo too.)
    photo: Mapped[str] = mapped_column("after", String(40))
    # started -> waiting -> approved, or returned (sent back) -> waiting again
    status: Mapped[str] = mapped_column(String(10), default="started")
    # Why it was sent back.
    note: Mapped[str | None] = mapped_column(String(300))
    decided_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("people.id", ondelete="SET NULL")
    )
    decided_at: Mapped[datetime | None]


class Photo(Base):
    """The pictures themselves. Kept here so they are as private as everything else."""

    __tablename__ = "photos"

    name: Mapped[str] = mapped_column(String(40), primary_key=True)
    data: Mapped[bytes] = mapped_column(LargeBinary)


class Reward(Base):
    """Something a person offers in exchange for points."""

    __tablename__ = "rewards"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(80))
    cost: Mapped[int]
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id", ondelete="CASCADE"))


class Idea(Base):
    """A suggested reward that nobody has offered yet. Anyone can change these."""

    __tablename__ = "ideas"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(80))
    cost: Mapped[int]


class Purchase(Base):
    """A reward someone spent points on."""

    __tablename__ = "purchases"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Copied from the reward, so editing or deleting it later changes nothing here.
    title: Mapped[str] = mapped_column(String(80))
    cost: Mapped[int]
    buyer_id: Mapped[int | None] = mapped_column(ForeignKey("people.id", ondelete="SET NULL"))
    giver_id: Mapped[int | None] = mapped_column(ForeignKey("people.id", ondelete="SET NULL"))
    # owed -> given, or cancelled (which gives the points back)
    status: Mapped[str] = mapped_column(String(10), default="owed")
    bought_at: Mapped[datetime]
