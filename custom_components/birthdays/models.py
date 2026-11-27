"""Pure date logic and data models for the Birthdays integration."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
import re
from typing import Any

_YEAR_FIRST = re.compile(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$")
_DAY_FIRST = re.compile(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})$")


def parse_date(value: str) -> date:
    """Parse a typed date of birth.

    Accepts year-first (1921-09-22, 1921/09/22) and day-first
    (22-09-1921, 22/09/1921, 22.09.1921) notations.
    Raises ValueError for anything else.
    """
    text = value.strip()
    if match := _YEAR_FIRST.match(text):
        year, month, day = match.groups()
    elif match := _DAY_FIRST.match(text):
        day, month, year = match.groups()
    else:
        raise ValueError(f"Invalid date: {value}")
    return date(int(year), int(month), int(day))


def birthday_in_year(date_of_birth: date, year: int) -> date:
    """Return the date a birthday is celebrated in a given year.

    People born on 29 February celebrate on 28 February in non-leap years.
    """
    try:
        return date_of_birth.replace(year=year)
    except ValueError:
        return date(year, 2, 28)


def next_birthday(date_of_birth: date, today: date) -> date:
    """Return the next birthday on or after today."""
    upcoming = birthday_in_year(date_of_birth, today.year)
    if upcoming < today:
        upcoming = birthday_in_year(date_of_birth, today.year + 1)
    return upcoming


def age_on(date_of_birth: date, day: date) -> int:
    """Return the age in full years on a given day."""
    years = day.year - date_of_birth.year
    if day < birthday_in_year(date_of_birth, day.year):
        years -= 1
    return max(years, 0)


@dataclass(frozen=True, slots=True)
class BirthdayInfo:
    """Calculated state of a single birthday."""

    subentry_id: str
    name: str
    date_of_birth: date
    icon: str | None
    next_birthday: date
    days_until: int
    age: int
    age_at_next_birthday: int
    attributes: dict[str, Any] = field(default_factory=dict)

    @property
    def is_today(self) -> bool:
        """Return True if the birthday is today."""
        return self.days_until == 0

    @classmethod
    def calculate(
        cls,
        *,
        subentry_id: str,
        name: str,
        date_of_birth: date,
        icon: str | None,
        today: date,
    ) -> BirthdayInfo:
        """Build the info for a person on a given day."""
        upcoming = next_birthday(date_of_birth, today)
        return cls(
            subentry_id=subentry_id,
            name=name,
            date_of_birth=date_of_birth,
            icon=icon,
            next_birthday=upcoming,
            days_until=(upcoming - today).days,
            age=age_on(date_of_birth, today),
            age_at_next_birthday=upcoming.year - date_of_birth.year,
        )
