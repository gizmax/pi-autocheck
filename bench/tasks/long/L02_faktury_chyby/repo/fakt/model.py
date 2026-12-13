"""Datový model dokladu. Peněžní hodnoty jsou vždy Decimal."""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


@dataclass
class Line:
    name: str
    qty: Decimal                       # záporné množství = dobropis
    unit_price: Decimal                # cena za kus bez DPH
    rate: str = "standard"             # název sazby, viz vat.RATES
    discount_pct: Decimal = Decimal(0)  # řádková sleva v procentech (0–100)


@dataclass
class Invoice:
    number: str
    issued: date
    customer: str
    lines: list = field(default_factory=list)
    due_days: int = 14
    discount: Decimal = Decimal(0)     # sleva na celý doklad v Kč (bez DPH)
    cash: bool = False                 # platba v hotovosti → zaokrouhlení na celé koruny
