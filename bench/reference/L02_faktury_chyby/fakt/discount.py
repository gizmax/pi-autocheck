"""Slevy.

Řádková sleva je v procentech a snižuje základ řádku.

Sleva na doklad je pevná částka v Kč. Rozpouští se mezi skupiny podle sazby DPH v poměru
jejich základů (`spread`). Podíly se zaokrouhlují na haléře; aby součet podílů dal PŘESNĚ
částku slevy, připadne haléřový rozdíl po zaokrouhlení skupině s největším základem
(při shodě té, jejíž název sazby je v abecedě dřív).
"""
from decimal import Decimal

from .money import q


def line_base(line):
    """Základ řádku po řádkové slevě, na haléře."""
    pct = Decimal(line.discount_pct)
    if not 0 <= pct <= 100:
        raise ValueError(f"řádková sleva mimo 0–100 %: {pct}")
    return q(Decimal(line.qty) * Decimal(line.unit_price) * (100 - pct) / 100)


def spread(discount, bases):
    """Rozdělí slevu mezi skupiny. `bases` = {sazba: základ}; vrací {sazba: podíl slevy}."""
    discount = q(discount)
    total = sum(bases.values(), Decimal(0))
    if discount < 0:
        raise ValueError("sleva nesmí být záporná")
    if discount > total:
        raise ValueError("sleva je vyšší než základ dokladu")
    if discount == 0:
        return {rate: Decimal("0.00") for rate in bases}
    shares = {rate: q(discount * base / total) for rate, base in bases.items()}
    rest = discount - sum(shares.values(), Decimal(0))
    if rest:
        biggest = min(bases, key=lambda rate: (-bases[rate], rate))
        shares[biggest] += rest
    return shares
