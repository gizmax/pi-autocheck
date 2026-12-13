"""Kontroly hodnot. Každá funkce vrací očištěnou hodnotu, nebo vyhodí ValidationError."""
import re

from .errors import ValidationError

CODE_RE = re.compile(r"^[A-Z]{2,4}-\d{3,5}$")


def check_code(code):
    code = str(code).strip().upper()
    if not CODE_RE.match(code):
        raise ValidationError(f"neplatný kód položky: {code!r}")
    return code


def check_name(name):
    name = " ".join(str(name).split())
    if not name:
        raise ValidationError("název nesmí být prázdný")
    if len(name) > 40:
        raise ValidationError("název je delší než 40 znaků")
    return name


def _whole(value, what):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{what} musí být celé číslo")
    if value < 0:
        raise ValidationError(f"{what} nesmí být záporné")
    return value


def check_qty(qty):
    return _whole(qty, "počet kusů")


def check_price(price):
    if isinstance(price, bool) or not isinstance(price, (int, float)):
        raise ValidationError("cena musí být číslo")
    if price < 0:
        raise ValidationError("cena nesmí být záporná")
    return round(float(price), 2)
