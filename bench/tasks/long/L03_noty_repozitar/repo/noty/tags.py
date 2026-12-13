"""Štítky."""
from .notes import get_note
from .store import load_notes, save_notes
from .textutil import normalize_tag


def tag_counts(path):
    """{štítek: počet poznámek}, klíče abecedně."""
    counts = {}
    for note in load_notes(path):
        for tag in note.tags:
            counts[tag] = counts.get(tag, 0) + 1
    return dict(sorted(counts.items()))


def add_tag(path, note_id, tag):
    tag = normalize_tag(tag)
    get_note(path, note_id)
    notes = load_notes(path)
    for note in notes:
        if note.id == note_id:
            note.tags = sorted(set(note.tags) | {tag})
            save_notes(path, notes)
            return note


def remove_tag(path, note_id, tag):
    tag = normalize_tag(tag)
    get_note(path, note_id)
    notes = load_notes(path)
    for note in notes:
        if note.id == note_id:
            note.tags = [t for t in note.tags if t != tag]
            save_notes(path, notes)
            return note


def rename_tag(path, old, new):
    """Přejmenuje štítek ve všech poznámkách (duplicity se sloučí). Vrací počet změněných poznámek."""
    old, new = normalize_tag(old), normalize_tag(new)
    notes = load_notes(path)
    changed = 0
    for note in notes:
        if old in note.tags and old != new:
            note.tags = sorted({new if t == old else t for t in note.tags})
            changed += 1
    save_notes(path, notes)
    return changed
