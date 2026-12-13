"""Základní operace s poznámkami.

První parametr každé funkce je úložiště (viz noty.repo). Čtecí funkce úložiště přečtou jednou
a nezapisují; měnící funkce ho přečtou jednou a zapíšou nejvýš jednou – a vůbec ne, když se
nic nezměnilo nebo když operace skončila chybou.
"""
from datetime import date

from .errors import NoteNotFound
from .model import Note
from .repo import as_repo
from .textutil import normalize_tags


def sort_notes(notes):
    """Připnuté první, pak podle id."""
    return sorted(notes, key=lambda n: (not n.pinned, n.id))


def find_note(notes, note_id):
    for note in notes:
        if note.id == note_id:
            return note
    raise NoteNotFound(note_id)


def list_notes(repo):
    """Všechny poznámky: připnuté první, pak podle id."""
    return sort_notes(as_repo(repo).load())


def get_note(repo, note_id):
    return find_note(as_repo(repo).load(), note_id)


def _clean_title(title):
    title = " ".join(str(title).split())
    if not title:
        raise ValueError("název nesmí být prázdný")
    return title


def add_note(repo, title, body="", tags=(), today=None):
    """Přidá poznámku; id = nejvyšší existující + 1. Vrací novou poznámku."""
    repo = as_repo(repo)
    title = _clean_title(title)
    tags = normalize_tags(tags)
    notes = repo.load()
    note = Note(id=max((n.id for n in notes), default=0) + 1, title=title, body=body, tags=tags,
                created=today or date.today().isoformat())
    notes.append(note)
    repo.save(notes)
    return note


def edit_note(repo, note_id, title=None, body=None):
    """Změní název a/nebo text (None = beze změny). Vrací upravenou poznámku."""
    repo = as_repo(repo)
    if title is not None:
        title = _clean_title(title)
    notes = repo.load()
    note = find_note(notes, note_id)
    before = (note.title, note.body)
    note.title = note.title if title is None else title
    note.body = note.body if body is None else body
    if (note.title, note.body) != before:
        repo.save(notes)
    return note


def pin_note(repo, note_id, pinned=True):
    repo = as_repo(repo)
    notes = repo.load()
    note = find_note(notes, note_id)
    if note.pinned != bool(pinned):
        note.pinned = bool(pinned)
        repo.save(notes)
    return note


def delete_note(repo, note_id):
    """Smaže poznámku a vrátí ji."""
    repo = as_repo(repo)
    notes = repo.load()
    note = find_note(notes, note_id)
    repo.save([n for n in notes if n.id != note_id])
    return note
