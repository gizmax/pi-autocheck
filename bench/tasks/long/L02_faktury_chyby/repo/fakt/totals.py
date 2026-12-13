"""Součty dokladu.

Postup: základy řádků (po řádkové slevě) se sečtou po sazbách, odečte se podíl slevy na doklad
a teprve Z ÚHRNU ZÁKLADU ZA SAZBU se spočítá DPH (ne po řádcích – jinak se sčítají haléřové
chyby). Skupiny jsou seřazené od nejvyšší sazby. Při platbě v hotovosti se celková částka
zaokrouhluje na celé koruny a rozdíl se uvádí jako `rounding`.
"""
from decimal import Decimal

from .discount import line_base, spread
from .money import round_cash
from .vat import rate_pct, vat_for


def summarize(invoice):
    """Vrací {"groups": [{rate, pct, base, vat, gross}], "base", "vat", "total", "rounding", "to_pay"}."""
    bases, vats = {}, {}
    for line in invoice.lines:
        base = line_base(line)
        bases[line.rate] = bases.get(line.rate, Decimal(0)) + base
        vats[line.rate] = vats.get(line.rate, Decimal(0)) + vat_for(base, line.rate)
    if invoice.discount:
        for rate, share in spread(invoice.discount, bases).items():
            bases[rate] -= share
            vats[rate] -= vat_for(share, rate)
    groups = []
    for rate in sorted(bases, key=lambda r: (-rate_pct(r), r)):
        vat = vats[rate]
        groups.append({"rate": rate, "pct": rate_pct(rate), "base": bases[rate], "vat": vat,
                       "gross": bases[rate] + vat})
    base = sum((g["base"] for g in groups), Decimal("0.00"))
    vat = sum((g["vat"] for g in groups), Decimal("0.00"))
    total = base + vat
    rounding = round_cash(total) - total if invoice.cash else Decimal("0.00")
    return {"groups": groups, "base": base, "vat": vat, "total": total,
            "rounding": rounding, "to_pay": total + rounding}
