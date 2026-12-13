"""Sazby DPH a výpočet daně ze základu."""
from decimal import Decimal

from .money import q

RATES = {"standard": Decimal(21), "reduced": Decimal(12), "zero": Decimal(0)}


def rate_pct(rate):
    try:
        return RATES[rate]
    except KeyError:
        raise ValueError(f"neznámá sazba DPH: {rate!r}") from None


def vat_for(base, rate):
    """DPH ze základu, zaokrouhlená na haléře."""
    return q(Decimal(base) * rate_pct(rate) / 100)
