"""ZASTARALÉ rozhraní úložiště – zůstává jen kvůli starším skriptům.

Nový kód používá `noty.repo` (FileRepository / MemoryRepository). Obě funkce fungují jako dřív,
jen hlásí DeprecationWarning a práci předávají FileRepository.
"""
import warnings

from .repo import FileRepository


def _warn(name):
    warnings.warn(f"noty.store.{name}() je zastaralé, použij noty.repo.FileRepository",
                  DeprecationWarning, stacklevel=3)


def load_notes(path):
    _warn("load_notes")
    return FileRepository(path).load()


def save_notes(path, notes):
    _warn("save_notes")
    FileRepository(path).save(notes)
