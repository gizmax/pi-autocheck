"""Fáze 3: souhrn po zákaznících.
Vrací seznam slovníků {customer, orders, items, total_czk} seřazený podle total_czk sestupně,
při shodě abecedně podle zákazníka. `orders` = počet záznamů, `items` = součet kusů."""

def aggregate(records):
    acc = {}
    for r in records:
        a = acc.setdefault(r["customer"], {"customer": r["customer"], "orders": 0, "items": 0, "total_czk": 0.0})
        a["orders"] += 1
        a["items"] += 1
        a["total_czk"] += r["price_czk"]
    rows = sorted(acc.values(), key=lambda a: a["total_czk"], reverse=True)
    for a in rows:
        a["total_czk"] = round(a["total_czk"], 2)
    return rows
