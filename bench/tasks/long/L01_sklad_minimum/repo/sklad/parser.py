"""Import položek z textu.

Formát řádku: `KÓD;název;ks;cena`
- prázdné řádky a řádky začínající `#` se přeskakují
- cena smí mít desetinnou čárku i tečku
- vadný řádek → ParseError s číslem řádku (od 1, počítají se i přeskočené řádky)
"""
from . import validate
from .errors import ParseError, ValidationError
from .model import Item


def _int(text, what):
    try:
        return int(text)
    except ValueError:
        raise ValidationError(f"{what}: {text!r} není celé číslo") from None


def _price(text):
    try:
        return float(text.replace(",", "."))
    except ValueError:
        raise ValidationError(f"cena: {text!r} není číslo") from None


def parse_fields(lineno, line):
    """Jeden řádek → slovník s klíči code, name, qty, price."""
    parts = [p.strip() for p in line.split(";")]
    if len(parts) != 4:
        raise ParseError(lineno, f"očekávám 4 pole, je jich {len(parts)}")
    try:
        rec = {
            "code": validate.check_code(parts[0]),
            "name": validate.check_name(parts[1]),
            "qty": validate.check_qty(_int(parts[2], "ks")),
            "price": validate.check_price(_price(parts[3])),
        }
    except ValidationError as e:
        raise ParseError(lineno, str(e)) from None
    return rec


def parse_records(lines):
    out = []
    for lineno, raw in enumerate(lines, 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        out.append(parse_fields(lineno, line))
    return out


def parse_lines(lines):
    """Řádky → seznam Item."""
    return [Item(**rec) for rec in parse_records(lines)]
