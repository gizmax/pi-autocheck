"""Data: čtení, formátování a výpočet splatnosti.

Splatnost = datum vystavení + počet dní. Pokud vyjde na sobotu, neděli nebo státní svátek,
posouvá se na NEJBLIŽŠÍ NÁSLEDUJÍCÍ PRACOVNÍ DEN (tedy den, který není víkend ani svátek).
Počítá se jen se svátky s pevným datem (Velikonoce se neřeší).
"""
from datetime import date, timedelta

# (měsíc, den)
HOLIDAYS = {(1, 1), (5, 1), (5, 8), (7, 5), (7, 6), (9, 28), (10, 28), (11, 17), (12, 24), (12, 25), (12, 26)}


def is_holiday(d):
    return (d.month, d.day) in HOLIDAYS


def is_working_day(d):
    return d.weekday() < 5 and not is_holiday(d)


def due_date(issued, days):
    if days < 0:
        raise ValueError("splatnost nemůže být záporná")
    d = issued + timedelta(days=days)
    if d.weekday() >= 5:
        d += timedelta(days=7 - d.weekday())
    if is_holiday(d):
        d += timedelta(days=1)
    return d


def parse_date(text):
    """Bere '2026-12-10' i '10. 12. 2026' (mezery nepovinné)."""
    text = str(text).strip()
    try:
        if "-" in text:
            y, m, d = (int(p) for p in text.split("-"))
        else:
            d, m, y = (int(p) for p in text.rstrip(".").split("."))
        return date(y, m, d)
    except (ValueError, TypeError):
        raise ValueError(f"neplatné datum: {text!r}") from None


def fmt_date(d):
    return f"{d.day}. {d.month}. {d.year}"
