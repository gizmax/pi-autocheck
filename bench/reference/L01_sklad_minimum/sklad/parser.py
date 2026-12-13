"""Import položek z textu.

Formát řádku: `KÓD;název;ks;cena[;minimum[;kategorie]]`
- prázdné řádky a řádky začínající `#` se přeskakují
- cena smí mít desetinnou čárku i tečku
- minimum a kategorie jsou nepovinné; prázdné pole znamená „neuvedeno“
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
    """Jeden řádek → slovník; klíče `min_qty` a `category` jen pokud byly na řádku uvedeny."""
    parts = [p.strip() for p in line.split(";")]
    if not 4 <= len(parts) <= 6:
        raise ParseError(lineno, f"očekávám 4 až 6 polí, je jich {len(parts)}")
    try:
        rec = {
            "code": validate.check_code(parts[0]),
            "name": validate.check_name(parts[1]),
            "qty": validate.check_qty(_int(parts[2], "ks")),
            "price": validate.check_price(_price(parts[3])),
        }
        if len(parts) > 4 and parts[4]:
            rec["min_qty"] = validate.check_min_qty(_int(parts[4], "minimum"))
        if len(parts) > 5 and parts[5]:
            rec["category"] = validate.check_category(parts[5])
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
    """Řádky → seznam Item (neuvedené nepovinné údaje mají výchozí hodnoty)."""
    return [Item(**rec) for rec in parse_records(lines)]
