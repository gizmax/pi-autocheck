"""Základní operace s poznámkami."""
from datetime import date

from .errors import NoteNotFound
from .model import Note
from .store import load_notes, save_notes
from .textutil import normalize_tags


def list_notes(path):
    """Všechny poznámky: připnuté první, pak podle id."""
    return sorted(load_notes(path), key=lambda n: (not n.pinned, n.id))


def get_note(path, note_id):
    for note in load_notes(path):
        if note.id == note_id:
            return note
    raise NoteNotFound(note_id)


def _clean_title(title):
    title = " ".join(str(title).split())
    if not title:
        raise ValueError("název nesmí být prázdný")
    return title


def add_note(path, title, body="", tags=(), today=None):
    """Přidá poznámku; id = nejvyšší existující + 1. Vrací novou poznámku."""
    title = _clean_title(title)
    tags = normalize_tags(tags)
    notes = load_notes(path)
    note = Note(id=max((n.id for n in notes), default=0) + 1, title=title, body=body, tags=tags,
                created=today or date.today().isoformat())
    notes.append(note)
    save_notes(path, notes)
    return note


def edit_note(path, note_id, title=None, body=None):
    """Změní název a/nebo text (None = beze změny). Vrací upravenou poznámku."""
    get_note(path, note_id)                 # ověření, že existuje
    if title is not None:
        title = _clean_title(title)
    notes = load_notes(path)
    for note in notes:
        if note.id == note_id:
            if title is not None:
                note.title = title
            if body is not None:
                note.body = body
            save_notes(path, notes)
            return note


def pin_note(path, note_id, pinned=True):
    get_note(path, note_id)
    notes = load_notes(path)
    for note in notes:
        if note.id == note_id:
            note.pinned = bool(pinned)
            save_notes(path, notes)
            return note


def delete_note(path, note_id):
    """Smaže poznámku a vrátí ji."""
    note = get_note(path, note_id)
    save_notes(path, [n for n in load_notes(path) if n.id != note_id])
    return note
