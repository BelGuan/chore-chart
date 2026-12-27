from datetime import date

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Person(Base):
    __tablename__ = "people"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40))


class Chore(Base):
    __tablename__ = "chores"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(80))
    points: Mapped[int]
    # Weekdays it repeats on, as digits. Monday is 0, so "03" = Monday and Thursday.
    days: Mapped[str] = mapped_column(String(7))
    # Empty means anyone can do it.
    person_id: Mapped[int | None] = mapped_column(
        ForeignKey("people.id", ondelete="SET NULL")
    )


class Proof(Base):
    """Before and after photos for one chore on one day."""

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
    # Photo file names in the uploads folder.
    before: Mapped[str | None] = mapped_column(String(40))
    after: Mapped[str | None] = mapped_column(String(40))
    # "started" while photos are being added, then "waiting" for approval.
    status: Mapped[str] = mapped_column(String(10), default="started")
