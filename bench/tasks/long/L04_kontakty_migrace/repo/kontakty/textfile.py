"""Textový formát 1.

Jeden kontakt na řádek, pole oddělená svislítkem:
    id|jméno|e-mail|telefon|štítky oddělené čárkou|narozen RRRRMMDD
Prázdné řádky a řádky začínající # se přeskakují. Formát nikdy nic nekontroloval, takže
v reálných souborech jsou překlepy, duplicitní id, víc adres v jednom poli apod.
"""
import os

from .errors import FormatError

FIELDS = ("id", "name", "email", "phone", "tags", "born")


def split_line(line):
    """Řádek → seznam ořezaných polí (bez kontroly počtu)."""
    return [part.strip() for part in line.rstrip("\n").split("|")]


def iter_records(lines):
    """Vrací (číslo řádku od 1, seznam polí) pro každý neprázdný nekomentářový řádek."""
    for lineno, raw in enumerate(lines, 1):
        if raw.strip() and not raw.lstrip().startswith("#"):
            yield lineno, split_line(raw)


def read_text(path):
    """Soubor → seznam slovníků s klíči FIELDS (vše řetězce). Chybějící soubor = prázdno."""
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for lineno, parts in iter_records(f):
            if len(parts) != len(FIELDS):
                raise FormatError(f"řádek {lineno}: očekávám {len(FIELDS)} polí, je jich {len(parts)}")
            out.append(dict(zip(FIELDS, parts)))
    return out


def write_text(path, records):
    with open(path, "w", encoding="utf-8") as f:
        for rec in records:
            f.write("|".join(str(rec.get(key, "")) for key in FIELDS) + "\n")
