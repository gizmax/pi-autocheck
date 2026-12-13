"""Výpisy."""
from .phones import format_phone


def format_contact(c):
    """`<id>: <jméno příjmení> <e-maily> tel. <telefony> [štítky] *narozen` – prázdné části se vynechají."""
    out = f"{c.id}: {c.full_name}"
    if c.emails:
        out += " <" + ", ".join(c.emails) + ">"
    if c.phones:
        out += " tel. " + ", ".join(format_phone(p) for p in c.phones)
    if c.tags:
        out += " [" + ", ".join(c.tags) + "]"
    if c.born:
        out += f" *{c.born}"
    return out


def format_list(contacts):
    return "".join(format_contact(c) + "\n" for c in contacts)


def format_upcoming(pairs):
    """Řádek na kontakt: `dnes: …` nebo `za N d.: …`."""
    return "".join(("dnes" if days == 0 else f"za {days} d.") + f": {format_contact(c)}\n" for c, days in pairs)


def format_problems(problems):
    """Hlášení migrace: řádek na problém, sloupce oddělené tabulátorem: řádek, závažnost, kód, popis."""
    return "".join(p.as_row() + "\n" for p in problems)


def migration_summary(result):
    return f"převedeno {len(result.contacts)}, přeskočeno {result.skipped}, varování {len(result.warnings)}\n"
