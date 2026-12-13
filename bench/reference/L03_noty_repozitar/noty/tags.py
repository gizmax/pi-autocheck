"""Štítky. První parametr je úložiště (viz noty.repo)."""
from .notes import find_note
from .repo import as_repo
from .textutil import normalize_tag


def count_tags(notes):
    counts = {}
    for note in notes:
        for tag in note.tags:
            counts[tag] = counts.get(tag, 0) + 1
    return dict(sorted(counts.items()))


def tag_counts(repo):
    """{štítek: počet poznámek}, klíče abecedně."""
    return count_tags(as_repo(repo).load())


def _retag(repo, note_id, change):
    notes = repo.load()
    note = find_note(notes, note_id)
    new_tags = sorted(change(set(note.tags)))
    if new_tags != note.tags:
        note.tags = new_tags
        repo.save(notes)
    return note


def add_tag(repo, note_id, tag):
    repo = as_repo(repo)
    tag = normalize_tag(tag)
    return _retag(repo, note_id, lambda tags: tags | {tag})


def remove_tag(repo, note_id, tag):
    repo = as_repo(repo)
    tag = normalize_tag(tag)
    return _retag(repo, note_id, lambda tags: tags - {tag})


def rename_tag(repo, old, new):
    """Přejmenuje štítek ve všech poznámkách (duplicity se sloučí). Vrací počet změněných poznámek."""
    repo = as_repo(repo)
    old, new = normalize_tag(old), normalize_tag(new)
    if old == new:
        return 0
    notes = repo.load()
    changed = 0
    for note in notes:
        if old in note.tags:
            note.tags = sorted({new if t == old else t for t in note.tags})
            changed += 1
    if changed:
        repo.save(notes)
    return changed
