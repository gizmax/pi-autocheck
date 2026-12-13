"""Exporty a statistiky. První parametr je úložiště (viz noty.repo)."""
import json

from .notes import sort_notes
from .repo import as_repo
from .tags import count_tags
from .textutil import word_count


def export_markdown(repo):
    out = ["# Poznámky", ""]
    for note in sort_notes(as_repo(repo).load()):
        out.append(f"## {note.id}. {note.title}" + (" [připnuto]" if note.pinned else ""))
        meta = note.created + "".join(f" #{t}" for t in note.tags)
        out.append(f"_{meta}_")
        if note.body.strip():
            out += ["", note.body.strip()]
        out.append("")
    return "\n".join(out)


def export_json(repo):
    notes = sort_notes(as_repo(repo).load())
    return json.dumps([n.to_dict() for n in notes], ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def stats(repo):
    """{"notes": počet, "pinned": počet, "words": slov v textech, "tags": {štítek: počet}}"""
    notes = as_repo(repo).load()
    return {"notes": len(notes), "pinned": sum(1 for n in notes if n.pinned),
            "words": sum(word_count(n.body) for n in notes), "tags": count_tags(notes)}
