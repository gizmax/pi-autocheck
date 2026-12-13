"""Úložiště poznámek jako objekt.

Úložištěm je cokoli, co má metody `load()` (vrací seznam Note) a `save(notes)`. Hotové jsou dvě
implementace: FileRepository (JSON soubor) a MemoryRepository (v paměti, hlavně pro testy).
`as_repo()` převádí to, co dostaly veřejné funkce knihovny, na úložiště – kvůli starším
skriptům přijme i cestu k souboru, ale ohlásí DeprecationWarning.
"""
import json
import os
import warnings

from .errors import StoreError
from .model import Note


class Repository:
    """Základ hotových úložišť (vlastní úložiště z něj dědit nemusí)."""

    def load(self):
        raise NotImplementedError

    def save(self, notes):
        raise NotImplementedError


class FileRepository(Repository):
    """JSON soubor {"notes": [...]}. Chybějící soubor = prázdno, poškozený → StoreError."""

    def __init__(self, path):
        self.path = os.fspath(path)

    def load(self):
        if not os.path.exists(self.path):
            return []
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            return [Note.from_dict(d) for d in data["notes"]]
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise StoreError(f"soubor {self.path} nejde přečíst: {e}") from None

    def save(self, notes):
        tmp = f"{self.path}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"notes": [n.to_dict() for n in sorted(notes, key=lambda n: n.id)]}, f,
                      ensure_ascii=False, indent=1)
            f.write("\n")
        os.replace(tmp, self.path)


class MemoryRepository(Repository):
    """Úložiště v paměti. Ven dává i dovnitř bere kopie, takže ho nejde změnit bokem."""

    def __init__(self, notes=()):
        self._notes = [n.copy() for n in notes]

    def load(self):
        return [n.copy() for n in self._notes]

    def save(self, notes):
        self._notes = [n.copy() for n in sorted(notes, key=lambda n: n.id)]


def as_repo(target, stacklevel=3):
    """Úložiště vrátí beze změny; cestu (str / os.PathLike) zabalí do FileRepository a varuje."""
    if callable(getattr(target, "load", None)) and callable(getattr(target, "save", None)):
        return target
    if isinstance(target, (str, os.PathLike)):
        warnings.warn("předávání cesty k souboru je zastaralé, použij noty.repo.FileRepository(cesta)",
                      DeprecationWarning, stacklevel=stacklevel)
        return FileRepository(target)
    raise TypeError(f"očekávám úložiště (load/save) nebo cestu, ne {type(target).__name__}")
