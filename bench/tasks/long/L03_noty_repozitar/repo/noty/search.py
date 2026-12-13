"""Hledání. Nerozlišuje velikost písmen ani diakritiku."""
from .notes import list_notes
from .textutil import fold, normalize_tag


def search(path, query, tag=None):
    """Poznámky, které obsahují VŠECHNA slova dotazu (v názvu, textu nebo štítcích).

    Prázdný dotaz vyhovuje všem. `tag` omezí výsledek na poznámky s daným štítkem.
    Pořadí jako u list_notes (připnuté první, pak id)."""
    words = fold(query).split()
    wanted = normalize_tag(tag) if tag else None
    out = []
    for note in list_notes(path):
        if wanted and wanted not in note.tags:
            continue
        haystack = fold(" ".join([note.title, note.body, " ".join(note.tags)]))
        if all(w in haystack for w in words):
            out.append(note)
    return out


def find_by_tag(path, tag):
    return search(path, "", tag=tag)
