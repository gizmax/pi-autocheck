"""Datový model – formát 2."""
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from .emails import normalize_email
from .phones import normalize_phone

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
KEYS = ("id", "first", "last", "emails", "phones", "tags", "born")


@dataclass
class Contact:
    id: int
    first: str
    last: str
    emails: list = field(default_factory=list)   # normalizované, bez duplicit, v původním pořadí
    phones: list = field(default_factory=list)   # mezinárodní tvar, bez duplicit, v původním pořadí
    tags: list = field(default_factory=list)     # malá písmena, seřazené, bez duplicit
    born: Optional[str] = None                   # 'RRRR-MM-DD' nebo None

    @property
    def full_name(self):
        return f"{self.first} {self.last}".strip()

    def to_dict(self):
        return {"id": self.id, "first": self.first, "last": self.last, "emails": list(self.emails),
                "phones": list(self.phones), "tags": list(self.tags), "born": self.born}

    @classmethod
    def from_dict(cls, d):
        return cls(**{key: d[key] for key in KEYS})

    def validate(self):
        """Zkontroluje, že kontakt odpovídá formátu 2; jinak ValueError."""
        if isinstance(self.id, bool) or not isinstance(self.id, int) or self.id < 1:
            raise ValueError(f"neplatné id: {self.id!r}")
        if not isinstance(self.first, str) or not isinstance(self.last, str) or not self.last.strip():
            raise ValueError("chybí příjmení")
        for name, items in (("emails", self.emails), ("phones", self.phones), ("tags", self.tags)):
            if not isinstance(items, list) or not all(isinstance(x, str) for x in items):
                raise ValueError(f"{name} musí být seznam řetězců")
            if len(set(items)) != len(items):
                raise ValueError(f"{name} obsahuje duplicity")
        if any(normalize_email(e) != e for e in self.emails):
            raise ValueError("e-mail není v normalizovaném tvaru")
        if any(normalize_phone(p) != p for p in self.phones):
            raise ValueError("telefon není v normalizovaném tvaru")
        if self.tags != sorted(self.tags) or any(not t or t != t.strip().lower() for t in self.tags):
            raise ValueError("štítky musí být malými písmeny a seřazené")
        if self.born is not None:
            if not isinstance(self.born, str) or not ISO_DATE_RE.match(self.born):
                raise ValueError(f"neplatné datum narození: {self.born!r}")
            date.fromisoformat(self.born)
        return self


def clean_tags(tags):
    return sorted({t.strip().lower() for t in tags if t.strip()})


def unique(items):
    """Bez duplicit, pořadí prvního výskytu."""
    return list(dict.fromkeys(items))
