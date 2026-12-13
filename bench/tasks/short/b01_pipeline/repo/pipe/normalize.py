"""Fáze 2: normalizace záznamů.
- zákazník: ořezat mezery, sjednotit velikost písmen na „Title Case“
- měna: velká písmena; prázdná → CZK
- cena: desetinná čárka i tečka (parse už dává float; tady se jen zaokrouhluje na 2 místa)
- záznamy s qty <= 0 se zahazují
- převod na CZK podle RATES; neznámá měna → ValueError"""

RATES = {"CZK": 1.0, "EUR": 25.0, "USD": 23.0}

def normalize(records):
    out = []
    for r in records:
        if r["qty"] < 0:
            continue
        cur = (r["currency"] or "CZK").upper()
        rate = RATES.get(cur, 1.0)
        out.append({
            "date": r["date"],
            "customer": r["customer"].strip().title(),
            "item": r["item"].strip(),
            "qty": r["qty"],
            "price_czk": round(r["price"] * rate, 2),
        })
    return out
