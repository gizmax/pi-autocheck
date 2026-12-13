"""Převod starého textového formátu 1 na formát 2 s kontrolou dat.

Každý řádek se zkontroluje celý – hlásí se VŠECHNY jeho problémy, ne jen první. Řádek
s aspoň jednou chybou se nepřevede; varování převodu nebrání.
"""
import re
from dataclasses import dataclass, field
from datetime import date

from .emails import normalize_email
from .model import Contact, clean_tags, unique
from .phones import normalize_phone
from .textfile import iter_records

_SPLIT = re.compile(r"[,;]")


@dataclass
class Problem:
    lineno: int
    code: str            # fields, id, duplicate-id, name, email, phone, born, no-contact
    message: str
    severity: str = "error"   # "error" nebo "warning"

    def as_row(self):
        return f"{self.lineno}\t{self.severity}\t{self.code}\t{self.message}"


@dataclass
class MigrationResult:
    contacts: list = field(default_factory=list)   # převedené kontakty podle id
    problems: list = field(default_factory=list)   # podle čísla řádku, v pořadí polí
    skipped: int = 0                               # počet nepřevedených řádků

    @property
    def errors(self):
        return [p for p in self.problems if p.severity == "error"]

    @property
    def warnings(self):
        return [p for p in self.problems if p.severity == "warning"]

    @property
    def ok(self):
        return not self.errors


def split_name(name):
    """'Jan Novák' → ('Jan', 'Novák'); 'Novák, Jan' → ('Jan', 'Novák'); 'Novák' → ('', 'Novák')."""
    name = " ".join(name.split())
    if "," in name:
        last, _, first = name.partition(",")
        return first.strip(), last.strip()
    first, _, last = name.rpartition(" ")
    return first, last


def parse_born(text):
    """'' → None; 'RRRRMMDD' nebo 'D. M. RRRR' → 'RRRR-MM-DD'; jinak ValueError."""
    text = text.strip()
    if not text:
        return None
    if re.fullmatch(r"\d{8}", text):
        y, m, d = int(text[:4]), int(text[4:6]), int(text[6:])
    elif re.fullmatch(r"\d{1,2}\.\s*\d{1,2}\.\s*\d{4}", text):
        d, m, y = (int(p) for p in text.split("."))
    else:
        raise ValueError(f"neplatné datum narození: {text!r}")
    return date(y, m, d).isoformat()


def _many(text, normalize):
    return unique(normalize(part) for part in _SPLIT.split(text) if part.strip())


def migrate_lines(lines):
    result = MigrationResult()
    seen = set()
    for lineno, parts in iter_records(lines):
        found = []

        def problem(code, message, severity="error"):
            found.append(Problem(lineno, code, message, severity))

        if len(parts) != 6:
            problem("fields", f"očekávám 6 polí, je jich {len(parts)}")
            result.problems += found
            result.skipped += 1
            continue
        raw_id, name, email, phone, tags, born = parts
        values = {}
        if raw_id.isascii() and raw_id.isdigit() and int(raw_id) > 0:
            values["id"] = int(raw_id)
            if values["id"] in seen:
                problem("duplicate-id", f"id {raw_id} už má jiný řádek")
        else:
            problem("id", f"neplatné id: {raw_id!r}")
        values["first"], values["last"] = split_name(name)
        if not values["last"]:
            problem("name", "chybí jméno")
        for key, code, text, normalize in (("emails", "email", email, normalize_email),
                                           ("phones", "phone", phone, normalize_phone),
                                           ("born", "born", born, None)):
            try:
                values[key] = parse_born(text) if normalize is None else _many(text, normalize)
            except ValueError as e:
                problem(code, str(e))
        if not any(p.severity == "error" for p in found):
            if not values["emails"] and not values["phones"]:
                problem("no-contact", "kontakt nemá e-mail ani telefon", "warning")
            seen.add(values["id"])
            result.contacts.append(Contact(tags=clean_tags(tags.split(",")), **values))
        else:
            result.skipped += 1
        result.problems += found
    result.contacts.sort(key=lambda c: c.id)
    return result
