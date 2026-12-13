"""Číselná řada dokladů: `RRRR-NNNN` (pořadí aspoň na čtyři místa, např. 2026-0042, 2026-10000).

Další číslo v roce = nejvyšší už použité pořadí TOHO ROKU + 1. Díry po stornovaných dokladech
se nevyplňují a číslo se nikdy nesmí opakovat. Čísla jiných let a řetězce, které nejsou platným
číslem dokladu, se ignorují. První doklad roku má pořadí 1.
"""
import re

NUMBER_RE = re.compile(r"^(\d{4})-(\d{4,})$")


def parse_number(text):
    """'2026-0042' → (2026, 42); jinak ValueError."""
    m = NUMBER_RE.match(str(text).strip())
    if not m:
        raise ValueError(f"neplatné číslo dokladu: {text!r}")
    return int(m.group(1)), int(m.group(2))


def format_number(year, seq):
    return f"{year}-{seq:04d}"


def next_number(existing, year):
    highest = 0
    for text in existing:
        try:
            y, seq = parse_number(text)
        except ValueError:
            continue
        if y == year:
            highest = max(highest, seq)
    return format_number(year, highest + 1)
