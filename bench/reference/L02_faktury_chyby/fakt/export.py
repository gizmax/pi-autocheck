"""Export řádků dokladu do CSV pro účetní program.

Oddělovač je středník, řádky končí `\\n`, první řádek je hlavička. Pole, které obsahuje
středník, uvozovku, konec řádku nebo začíná/končí mezerou, se uzavře do uvozovek a uvozovky
uvnitř se ZDVOJÍ (běžná konvence CSV – výstup musí jít načíst modulem `csv`).
Čísla se píšou s desetinnou tečkou.
"""
from .discount import line_base
from .vat import rate_pct, vat_for

HEADER = ["doklad", "polozka", "mnozstvi", "cena", "sleva_pct", "zaklad", "sazba", "dph"]


def csv_field(value):
    text = str(value)
    if any(ch in text for ch in ';"\n\r') or text != text.strip():
        return '"' + text.replace('"', '""') + '"'
    return text


def csv_row(values):
    return ";".join(csv_field(v) for v in values)


def export_lines(invoice):
    rows = [csv_row(HEADER)]
    for line in invoice.lines:
        base = line_base(line)
        rows.append(csv_row([invoice.number, line.name, line.qty, line.unit_price, line.discount_pct,
                             base, rate_pct(line.rate), vat_for(base, line.rate)]))
    return "\n".join(rows) + "\n"
