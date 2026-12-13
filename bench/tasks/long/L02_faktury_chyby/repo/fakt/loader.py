"""Načtení dokladu z JSON.

{"number": "2026-0007", "issued": "2026-12-10", "customer": "…", "due_days": 14,
 "discount": "100", "cash": false,
 "lines": [{"name": "…", "qty": "2", "unit_price": "10,50", "rate": "standard", "discount_pct": "5"}]}
"""
import json
from decimal import Decimal

from .dates import parse_date
from .model import Invoice, Line
from .money import parse_amount
from .numbering import parse_number
from .vat import rate_pct


def _need(d, key, where):
    if key not in d:
        raise ValueError(f"{where}: chybí pole {key!r}")
    return d[key]


def line_from_dict(d, index):
    where = f"řádek {index}"
    name = str(_need(d, "name", where)).strip()
    if not name:
        raise ValueError(f"{where}: prázdný název")
    rate = d.get("rate", "standard")
    rate_pct(rate)
    return Line(name=name, qty=parse_amount(_need(d, "qty", where)),
                unit_price=parse_amount(_need(d, "unit_price", where)), rate=rate,
                discount_pct=parse_amount(d.get("discount_pct", "0")))


def invoice_from_dict(d):
    number = str(_need(d, "number", "doklad"))
    parse_number(number)
    lines = [line_from_dict(ld, i) for i, ld in enumerate(_need(d, "lines", "doklad"), 1)]
    if not lines:
        raise ValueError("doklad: žádné řádky")
    return Invoice(number=number, issued=parse_date(_need(d, "issued", "doklad")),
                   customer=str(_need(d, "customer", "doklad")), lines=lines,
                   due_days=int(d.get("due_days", 14)), discount=parse_amount(d.get("discount", "0")),
                   cash=bool(d.get("cash", False)))


def load(path):
    with open(path, encoding="utf-8") as f:
        return invoice_from_dict(json.load(f))
