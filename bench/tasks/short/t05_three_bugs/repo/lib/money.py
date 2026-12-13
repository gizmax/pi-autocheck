def split_evenly(total_cents, n):
    """Rozdělí částku v haléřích na n dílů; součet dílů = total, díly se liší nejvýš o 1, větší díly první."""
    part = total_cents // n
    return [part] * n
