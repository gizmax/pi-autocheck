"""Výstupy pro člověka i stroj. Funkce jen formátují, nic nepočítají ze skladu samy."""
import json

HEADER = "  KÓD       NÁZEV                    KS   MIN       CENA     HODNOTA KATEGORIE"


def render_table(items):
    """Tabulka položek. Řádek začíná příznakem: `!` = pod minimem, `.` = v pořádku."""
    lines = [HEADER]
    for it in items:
        flag = "!" if it.is_low else "."
        lines.append(f"{flag} {it.code:<9} {it.name:<20} {it.qty:>6} {it.min_qty:>5} "
                     f"{it.price:>10.2f} {it.value:>11.2f} {it.category}")
    total = round(sum(it.value for it in items), 2)
    lines.append(f"celkem položek: {len(items)}, hodnota: {total:.2f}")
    return "\n".join(lines) + "\n"


def _row(it):
    d = it.to_dict()
    d["value"] = it.value
    return d


def render_json(items):
    return json.dumps([_row(it) for it in items], ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def render_low(items):
    """Seznam položek pod minimem: `<kód> <název>: <ks>/<minimum>, chybí <schodek>`."""
    if not items:
        return "vše nad minimem\n"
    lines = [f"{it.code} {it.name}: {it.qty}/{it.min_qty}, chybí {it.deficit}" for it in items]
    return "\n".join(lines) + "\n"


def render_low_json(items):
    rows = []
    for it in items:
        d = _row(it)
        d["deficit"] = it.deficit
        rows.append(d)
    return json.dumps(rows, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def render_categories(summary):
    """Jeden řádek na kategorii (abecedně): `<kategorie>: položek N, kusů N, hodnota X, pod minimem N`."""
    lines = []
    for cat in sorted(summary):
        s = summary[cat]
        lines.append(f"{cat}: položek {s['items']}, kusů {s['qty']}, hodnota {s['value']:.2f}, pod minimem {s['low']}")
    return "\n".join(lines) + ("\n" if lines else "")
