"""Výstupy pro člověka i stroj. Funkce jen formátují, nic nepočítají ze skladu samy."""
import json

HEADER = "KÓD       NÁZEV                    KS       CENA     HODNOTA"


def render_table(items):
    """Tabulka položek a souhrnný řádek."""
    lines = [HEADER]
    for it in items:
        lines.append(f"{it.code:<9} {it.name:<20} {it.qty:>6} {it.price:>10.2f} {it.value:>11.2f}")
    total = round(sum(it.value for it in items), 2)
    lines.append(f"celkem položek: {len(items)}, hodnota: {total:.2f}")
    return "\n".join(lines) + "\n"


def _row(it):
    d = it.to_dict()
    d["value"] = it.value
    return d


def render_json(items):
    return json.dumps([_row(it) for it in items], ensure_ascii=False, indent=2, sort_keys=True) + "\n"

