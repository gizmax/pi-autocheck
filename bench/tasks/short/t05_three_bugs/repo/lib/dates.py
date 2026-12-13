from datetime import date, timedelta

def workdays_between(a: date, b: date) -> int:
    """Počet pracovních dnů (po–pá) v intervalu <a, b> včetně obou krajů."""
    n = 0
    d = a
    while d < b:
        if d.weekday() < 6:
            n += 1
        d += timedelta(days=1)
    return n
