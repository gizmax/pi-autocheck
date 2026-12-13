"""Fáze 4: textová zpráva. Tahle fáze je v pořádku, NEMĚŇ ji."""

def render(rows):
    lines = ["zákazník;objednávky;kusy;celkem CZK"]
    for a in rows:
        lines.append(f"{a['customer']};{a['orders']};{a['items']};{a['total_czk']:.2f}")
    lines.append(f"CELKEM;{sum(a['orders'] for a in rows)};{sum(a['items'] for a in rows)};{sum(a['total_czk'] for a in rows):.2f}")
    return "\n".join(lines) + "\n"
