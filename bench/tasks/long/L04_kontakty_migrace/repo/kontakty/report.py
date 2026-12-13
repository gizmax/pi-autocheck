"""Výpisy."""
from .dates import format_cz, parse_compact
from .phones import format_phone


def format_contact(c):
    """`<id>: <jméno> <e-mail> tel. <telefon> [štítky] *narozen` – prázdné části se vynechají."""
    out = f"{c.id}: {c.name}"
    if c.email:
        out += f" <{c.email}>"
    if c.phone:
        out += f" tel. {format_phone(c.phone)}"
    if c.tags:
        out += " [" + ", ".join(c.tags) + "]"
    if c.born:
        out += f" *{format_cz(parse_compact(c.born))}"
    return out


def format_list(contacts):
    return "".join(format_contact(c) + "\n" for c in contacts)


def format_upcoming(pairs):
    """Řádek na kontakt: `dnes: …` nebo `za N d.: …`."""
    return "".join(("dnes" if days == 0 else f"za {days} d.") + f": {format_contact(c)}\n" for c, days in pairs)
