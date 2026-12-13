"""Adresář nad souborem ve formátu 2. Každá změna se hned ukládá."""
from . import query
from .dates import days_until_birthday, parse_iso
from .emails import normalize_email
from .errors import NotFound
from .jsonfile import read_json, write_json
from .model import Contact, clean_tags, unique
from .phones import normalize_phone
from .text import fold, squeeze


class AddressBook:
    def __init__(self, path):
        self.path = path
        self.contacts = read_json(path)

    def save(self):
        write_json(self.path, self.contacts)

    def all(self):
        """Podle příjmení, jména a id (bez ohledu na diakritiku a velikost písmen)."""
        return sorted(self.contacts, key=lambda c: (fold(c.last), fold(c.first), c.id))

    def get(self, contact_id):
        for c in self.contacts:
            if c.id == contact_id:
                return c
        raise NotFound(contact_id)

    def add(self, first, last, emails=(), phones=(), tags=(), born=None):
        contact = Contact(id=max((c.id for c in self.contacts), default=0) + 1,
                          first=squeeze(first), last=squeeze(last),
                          emails=unique(normalize_email(e) for e in emails),
                          phones=unique(normalize_phone(p) for p in phones),
                          tags=clean_tags(tags), born=born or None).validate()
        self.contacts.append(contact)
        self.save()
        return contact

    def remove(self, contact_id):
        contact = self.get(contact_id)
        self.contacts.remove(contact)
        self.save()
        return contact

    def find(self, text):
        """Kontakty vyhovující dotazu (syntaxe viz query.py), v pořadí jako all()."""
        terms = query.parse(text)
        return [c for c in self.all()
                if query.matches(terms, {"name": [c.full_name], "email": c.emails, "phone": c.phones, "tag": c.tags})]

    def birthdays(self, month):
        """Kontakty narozené v daném měsíci, podle dne a pak jako all()."""
        if not 1 <= month <= 12:
            raise ValueError("měsíc musí být 1–12")
        hits = [c for c in self.all() if c.born and parse_iso(c.born).month == month]
        return sorted(hits, key=lambda c: parse_iso(c.born).day)

    def upcoming(self, today, days=30):
        """[(kontakt, za kolik dní má narozeniny)] pro nejbližších `days` dní, nejbližší první."""
        pairs = [(c, days_until_birthday(parse_iso(c.born), today)) for c in self.all() if c.born]
        return sorted((p for p in pairs if p[1] <= days), key=lambda p: p[1])
