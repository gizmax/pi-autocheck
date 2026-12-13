"""Dotazy pro hledání v adresáři.

Dotaz je řada slov oddělených mezerou a kontakt musí vyhovět VŠEM. Slovo `pole:hodnota` hledá
jen v daném poli (name, email, phone, tag), obyčejné slovo ve všech polích. Hledá se podřetězec
bez ohledu na diakritiku a velikost písmen; v telefonech se porovnávají jen číslice (a slovo
bez pole se s telefonem porovnává, jen když obsahuje aspoň tři číslice). Neznámé pole → ValueError.

Kontakt se modulu předává jako slovník {pole: seznam řetězců}, takže modul nezávisí na modelu.
"""
from .text import digits, fold

FIELDS = ("name", "email", "phone", "tag")


def parse(query):
    """'tag:klient novak' → [('tag', 'klient'), (None, 'novak')]"""
    terms = []
    for word in fold(query).split():
        field, sep, value = word.partition(":")
        if sep and value:
            if field not in FIELDS:
                raise ValueError(f"neznámé pole v dotazu: {field!r}")
            terms.append((field, value))
        else:
            terms.append((None, word))
    return terms


def _hit(field, needle, values):
    if field == "phone":
        return bool(digits(needle)) and any(digits(needle) in digits(v) for v in values)
    return any(needle in fold(v) for v in values)


def matches(terms, record):
    for field, needle in terms:
        if field is not None:
            ok = _hit(field, needle, record.get(field, []))
        else:
            ok = any(_hit(f, needle, record.get(f, [])) for f in FIELDS
                     if f != "phone" or len(digits(needle)) >= 3)
        if not ok:
            return False
    return True
