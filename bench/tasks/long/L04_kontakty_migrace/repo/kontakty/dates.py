"""Data narození a narozeniny."""
import re
from datetime import date


def parse_compact(text):
    """'19800115' → date; jinak ValueError."""
    if not re.fullmatch(r"\d{8}", str(text)):
        raise ValueError(f"neplatné datum: {text!r}")
    return date(int(text[:4]), int(text[4:6]), int(text[6:]))


def parse_iso(text):
    """'1980-01-15' → date; jinak ValueError (přísně RRRR-MM-DD)."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(text)):
        raise ValueError(f"neplatné datum: {text!r}")
    return date.fromisoformat(text)


def format_cz(d):
    return f"{d.day}. {d.month}. {d.year}"


def next_birthday(born, today):
    """Nejbližší narozeniny ode dneška včetně. Narození 29. 2. slaví v nepřestupném roce 28. 2."""
    for year in (today.year, today.year + 1):
        try:
            candidate = born.replace(year=year)
        except ValueError:
            candidate = date(year, 2, 28)
        if candidate >= today:
            return candidate
    raise AssertionError("nedosažitelné")


def days_until_birthday(born, today):
    return (next_birthday(born, today) - today).days


def age_on(born, day):
    """Věk v celých letech k danému dni."""
    return day.year - born.year - ((day.month, day.day) < (born.month, born.day))
