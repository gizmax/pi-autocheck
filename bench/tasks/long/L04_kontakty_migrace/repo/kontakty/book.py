"""Adresář nad textovým souborem (formát 1). Každá změna se hned ukládá."""
from . import query
from .dates import days_until_birthday, parse_compact
from .emails import normalize_email
from .errors import NotFound
from .model import Contact
from .phones import normalize_phone
from .text import fold, squeeze
from .textfile import read_text, write_text


class AddressBook:
    def __init__(self, path):
        self.path = path
        self.contacts = [Contact.from_record(rec) for rec in read_text(path)]

    def save(self):
        write_text(self.path, [c.to_record() for c in sorted(self.contacts, key=lambda c: c.id)])

    def all(self):
        """Podle jména a id (bez ohledu na diakritiku a velikost písmen)."""
        return sorted(self.contacts, key=lambda c: (fold(c.name), c.id))

    def get(self, contact_id):
        for c in self.contacts:
            if c.id == contact_id:
                return c
        raise NotFound(contact_id)

    def add(self, name, email="", phone="", tags=()):
        contact = Contact(id=max((c.id for c in self.contacts), default=0) + 1, name=squeeze(name),
                          email=normalize_email(email) if email else "",
                          phone=normalize_phone(phone) if phone else "",
                          tags=sorted({t.strip().lower() for t in tags if t.strip()}))
        if not contact.name:
            raise ValueError("chybí jméno")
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
                if query.matches(terms, {"name": [c.name], "email": [c.email], "phone": [c.phone], "tag": c.tags})]

    def _born(self, contact):
        try:
            return parse_compact(contact.born)
        except ValueError:
            return None

    def birthdays(self, month):
        """Kontakty narozené v daném měsíci, podle dne."""
        if not 1 <= month <= 12:
            raise ValueError("měsíc musí být 1–12")
        hits = [c for c in self.all() if self._born(c) and self._born(c).month == month]
        return sorted(hits, key=lambda c: self._born(c).day)

    def upcoming(self, today, days=30):
        """[(kontakt, za kolik dní má narozeniny)] pro nejbližších `days` dní, nejbližší první."""
        pairs = [(c, days_until_birthday(self._born(c), today)) for c in self.all() if self._born(c)]
        return sorted((p for p in pairs if p[1] <= days), key=lambda p: p[1])
