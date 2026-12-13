"""Textové výpisy pro příkazovou řádku."""
from .textutil import snippet, word_count


def note_line(note):
    """Jednořádkový výpis: `*` u připnuté, id, název, štítky."""
    mark = "*" if note.pinned else " "
    tag_text = "".join(f" #{t}" for t in note.tags)
    return f"{mark}{note.id:>3} {note.title}{tag_text}\n"


def note_detail(note):
    """Víceřádkový detail poznámky."""
    lines = [note.title, "=" * len(note.title)]
    lines.append(f"vytvořeno: {note.created or '?'}" + (", připnuto" if note.pinned else ""))
    if note.tags:
        lines.append("štítky: " + ", ".join(note.tags))
    if note.body.strip():
        lines.append(f"({word_count(note.body)} slov) {snippet(note.body, 60)}")
    return "\n".join(lines) + "\n"


def stats_line(s):
    return f"poznámek {s['notes']}, připnutých {s['pinned']}, slov {s['words']}, štítků {len(s['tags'])}\n"
