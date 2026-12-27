"""Which days a chore is due. The page gets the answers from here, so there is one set of rules."""
from calendar import monthrange
from datetime import date, timedelta

from .models import Chore

# Big chores come round rarely, so they can still be finished a few days late.
LATE_DAYS = {"weekly": 0, "biweekly": 6, "monthly": 6}


def is_due(chore: Chore, day: date) -> bool:
    if chore.repeat == "weekly":
        return str(day.weekday()) in chore.days
    if day < chore.first_day:
        return False
    if chore.repeat == "biweekly":
        return (day - chore.first_day).days % 14 == 0
    # Monthly, on the same date. The 31st becomes the last day of a shorter month.
    last = monthrange(day.year, day.month)[1]
    return day.day == min(chore.first_day.day, last)


def due_days(chore: Chore, start: date, end: date) -> list[date]:
    days = (start + timedelta(days=n) for n in range((end - start).days + 1))
    return [day for day in days if is_due(chore, day)]
