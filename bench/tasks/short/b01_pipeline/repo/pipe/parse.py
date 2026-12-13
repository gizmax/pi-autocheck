"""Fáze 1: načtení řádků logu objednávek.
Formát řádku: `<ISO datum>;<zákazník>;<položka>;<ks>;<cena za kus>;<měna>`
Prázdné řádky a řádky začínající # se přeskakují. Vadný řádek → ParseError s číslem řádku."""

class ParseError(ValueError):
    def __init__(self, lineno, msg):
        super().__init__(f"řádek {lineno}: {msg}")
        self.lineno = lineno

def parse_lines(lines):
    out = []
    for i, raw in enumerate(lines):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(";")
        if len(parts) != 6:
            raise ParseError(i, "očekávám 6 polí")
        date, customer, item, qty, price, cur = parts
        try:
            out.append({"date": date, "customer": customer, "item": item,
                        "qty": int(qty), "price": float(price), "currency": cur})
        except ValueError:
            raise ParseError(i, "špatné číslo")
    return out
