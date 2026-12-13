"""Hledání. Nerozlišuje velikost písmen ani diakritiku. První parametr je úložiště."""
from .notes import sort_notes
from .repo import as_repo
from .textutil import fold, normalize_tag


def search(repo, query, tag=None):
    """Poznámky, které obsahují VŠECHNA slova dotazu (v názvu, textu nebo štítcích).

    Prázdný dotaz vyhovuje všem. `tag` omezí výsledek na poznámky s daným štítkem.
    Pořadí jako u list_notes (připnuté první, pak id)."""
    repo = as_repo(repo)
    words = fold(query).split()
    wanted = normalize_tag(tag) if tag else None
    out = []
    for note in sort_notes(repo.load()):
        if wanted and wanted not in note.tags:
            continue
        haystack = fold(" ".join([note.title, note.body, " ".join(note.tags)]))
        if all(w in haystack for w in words):
            out.append(note)
    return out


def find_by_tag(repo, tag):
    return search(as_repo(repo), "", tag=tag)
