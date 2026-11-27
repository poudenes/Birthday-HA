"""Tests for the birthday date calculations."""

from datetime import date

import pytest

from custom_components.birthdays.models import (
    BirthdayInfo,
    age_on,
    birthday_in_year,
    next_birthday,
    parse_date,
)


@pytest.mark.parametrize(
    "text",
    [
        "1921-09-22",
        "1921/9/22",
        "22-09-1921",
        "22/09/1921",
        "22.9.1921",
        " 22-09-1921 ",
    ],
)
def test_parse_date(text: str) -> None:
    """Typed dates are accepted in common notations."""
    assert parse_date(text) == date(1921, 9, 22)


@pytest.mark.parametrize(
    "text", ["", "22-09-21", "1921-13-01", "31-02-1921", "yesterday"]
)
def test_parse_date_invalid(text: str) -> None:
    """Invalid dates are rejected."""
    with pytest.raises(ValueError):
        parse_date(text)


@pytest.mark.parametrize(
    ("dob", "year", "expected"),
    [
        (date(1921, 9, 22), 2026, date(2026, 9, 22)),
        (date(2000, 2, 29), 2027, date(2027, 2, 28)),
        (date(2000, 2, 29), 2028, date(2028, 2, 29)),
    ],
)
def test_birthday_in_year(dob: date, year: int, expected: date) -> None:
    """Birthdays are moved to 28 February in non-leap years."""
    assert birthday_in_year(dob, year) == expected


@pytest.mark.parametrize(
    ("dob", "today", "expected"),
    [
        (date(1921, 9, 22), date(2026, 9, 21), date(2026, 9, 22)),
        (date(1921, 9, 22), date(2026, 9, 22), date(2026, 9, 22)),
        (date(1921, 9, 22), date(2026, 9, 23), date(2027, 9, 22)),
        (date(2000, 2, 29), date(2026, 3, 1), date(2027, 2, 28)),
    ],
)
def test_next_birthday(dob: date, today: date, expected: date) -> None:
    """The next birthday is today or later."""
    assert next_birthday(dob, today) == expected


@pytest.mark.parametrize(
    ("dob", "day", "expected"),
    [
        (date(1921, 9, 22), date(2026, 9, 21), 104),
        (date(1921, 9, 22), date(2026, 9, 22), 105),
        (date(2000, 2, 29), date(2027, 2, 28), 27),
        (date(2026, 5, 1), date(2026, 4, 1), 0),
    ],
)
def test_age_on(dob: date, day: date, expected: int) -> None:
    """Age is counted in full years."""
    assert age_on(dob, day) == expected


def test_calculate() -> None:
    """All values are calculated for a given day."""
    info = BirthdayInfo.calculate(
        subentry_id="abc",
        name="Frodo Baggins",
        date_of_birth=date(1921, 9, 22),
        icon=None,
        today=date(2026, 9, 12),
    )
    assert info.days_until == 10
    assert info.age == 104
    assert info.age_at_next_birthday == 105
    assert info.next_birthday == date(2026, 9, 22)
    assert not info.is_today
