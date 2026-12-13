"""Úložiště poznámek: JSON soubor {"notes": [...]}.

Chybějící soubor znamená prázdný seznam. Poškozený soubor → StoreError.
Zápis jde přes dočasný soubor a přejmenování, aby se při pádu neztratila data.
"""
import json
import os

from .errors import StoreError
from .model import Note


def load_notes(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return [Note.from_dict(d) for d in data["notes"]]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise StoreError(f"soubor {path} nejde přečíst: {e}") from None


def save_notes(path, notes):
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"notes": [n.to_dict() for n in sorted(notes, key=lambda n: n.id)]}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, path)
