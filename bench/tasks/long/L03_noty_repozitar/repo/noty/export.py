"""Exporty a statistiky."""
import json

from .notes import list_notes
from .tags import tag_counts
from .textutil import word_count


def export_markdown(path):
    out = ["# Poznámky", ""]
    for note in list_notes(path):
        out.append(f"## {note.id}. {note.title}" + (" [připnuto]" if note.pinned else ""))
        meta = note.created + "".join(f" #{t}" for t in note.tags)
        out.append(f"_{meta}_")
        if note.body.strip():
            out += ["", note.body.strip()]
        out.append("")
    return "\n".join(out)


def export_json(path):
    return json.dumps([n.to_dict() for n in list_notes(path)], ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def stats(path):
    """{"notes": počet, "pinned": počet, "words": slov v textech, "tags": {štítek: počet}}"""
    notes = list_notes(path)
    return {"notes": len(notes), "pinned": sum(1 for n in notes if n.pinned),
            "words": sum(word_count(n.body) for n in notes), "tags": tag_counts(path)}
