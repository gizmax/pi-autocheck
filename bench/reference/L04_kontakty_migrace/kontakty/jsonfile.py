"""Formát 2: JSON {"format": 2, "contacts": [ {id, first, last, emails, phones, tags, born}, … ]}.

Zápis je deterministický (kontakty podle id, odsazení 2 mezery, bez escapování diakritiky,
na konci nový řádek), takže stejný adresář dá vždy bajt po bajtu stejný soubor.
Čtení je přísné: cokoli, co neodpovídá formátu, skončí FormatError.
"""
import json
import os

from .errors import FormatError, NeedsMigration
from .model import KEYS, Contact

FORMAT = 2


def looks_like_json(text):
    return text.lstrip().startswith("{")


def dumps(contacts):
    data = {"format": FORMAT, "contacts": [c.to_dict() for c in sorted(contacts, key=lambda c: c.id)]}
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def loads(text):
    if not looks_like_json(text):
        raise NeedsMigration("soubor je ve starém formátu 1; převeď ho příkazem migrate")
    try:
        data = json.loads(text)
    except ValueError as e:
        raise FormatError(f"neplatný JSON: {e}") from None
    if data.get("format") != FORMAT:
        raise FormatError(f"nepodporovaný formát: {data.get('format')!r}")
    if not isinstance(data.get("contacts"), list):
        raise FormatError("chybí seznam contacts")
    contacts, seen = [], set()
    for index, d in enumerate(data["contacts"]):
        try:
            if not isinstance(d, dict) or set(d) != set(KEYS):
                raise ValueError("očekávám právě klíče " + ", ".join(KEYS))
            contact = Contact.from_dict(d).validate()
            if contact.id in seen:
                raise ValueError(f"duplicitní id {contact.id}")
        except ValueError as e:
            raise FormatError(f"kontakt č. {index + 1}: {e}") from None
        seen.add(contact.id)
        contacts.append(contact)
    return contacts


def read_json(path):
    """Chybějící soubor = prázdný adresář."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return loads(f.read())


def write_json(path, contacts):
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(dumps(contacts))
    os.replace(tmp, path)
