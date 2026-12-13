"""Peníze: zaokrouhlování, čtení a formátování částek.

- `q(x)` zaokrouhlí na haléře, polovina vždy od nuly (0,125 → 0,13; -0,125 → -0,13)
- `round_cash(x)` zaokrouhlí na celé koruny stejným pravidlem
- `parse_amount("1 234,50")` → Decimal("1234.50"); bere čárku i tečku, mezery jako oddělovač tisíců
- `fmt(x)` → "1 234,50 Kč": tisíce oddělené mezerou, desetinná čárka, dvě místa;
  záporná částka má znaménko těsně před první číslicí ("-1 234,50 Kč");
  nula se píše vždy bez znaménka, i když vznikla zaokrouhlením záporné částky
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CENT = Decimal("0.01")
CROWN = Decimal("1")


def q(x):
    return Decimal(x).quantize(CENT, rounding=ROUND_HALF_UP)


def round_cash(x):
    return Decimal(x).quantize(CROWN, rounding=ROUND_HALF_UP).quantize(CENT)


def parse_amount(text):
    cleaned = str(text).replace(" ", "").replace(" ", "").replace(",", ".")
    if cleaned.endswith("Kč"):
        cleaned = cleaned[:-2]
    try:
        value = Decimal(cleaned)
    except InvalidOperation:
        raise ValueError(f"neplatná částka: {text!r}") from None
    if not value.is_finite():
        raise ValueError(f"neplatná částka: {text!r}")
    return value


def _group(digits):
    """'1234567' → '1 234 567'"""
    out = []
    while len(digits) > 3:
        out.insert(0, digits[-3:])
        digits = digits[:-3]
    out.insert(0, digits)
    return " ".join(out)


def fmt_number(x):
    """Částka bez měny: '1 234,50'."""
    x = q(x)
    sign = "-" if x < 0 else ""
    whole, frac = str(abs(x)).split(".")
    return f"{sign}{_group(whole)},{frac}"


def fmt(x):
    return fmt_number(x) + " Kč"


def fmt_qty(x):
    """Množství bez zbytečných nul: 2 → '2', 2.50 → '2,5'."""
    x = Decimal(x)
    text = format(x.normalize(), "f") if x != x.to_integral_value() else str(x.to_integral_value())
    return text.replace(".", ",")
