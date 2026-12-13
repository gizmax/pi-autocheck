"""Úložiště: jeden JSON soubor.

Verze 2: {"version": 2, "items": [{code, name, qty, price, min_qty, category}, …],
          "movements": [{code, delta, note}, …]}
Verze 1 neměla u položek `min_qty` a `category`; při čtení se doplní výchozí hodnoty
a při nejbližším uložení se soubor zapíše už jako verze 2.
Chybějící soubor = prázdný sklad. Novější (neznámá) verze → StorageError.
"""
import json
import os

from .errors import StorageError
from .model import Item, Movement

SCHEMA_VERSION = 2


def load(path):
    """Vrací (slovník kód → Item, seznam Movement)."""
    if not os.path.exists(path):
        return {}, []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise StorageError(f"soubor {path} nejde přečíst: {e}") from None
    version = data.get("version", 1) if isinstance(data, dict) else None
    if not isinstance(version, int) or not 1 <= version <= SCHEMA_VERSION:
        raise StorageError(f"soubor {path} má nepodporovanou verzi {version!r}")
    items = {}
    for d in data.get("items", []):
        it = Item.from_dict(d)
        items[it.code] = it
    movements = [Movement.from_dict(d) for d in data.get("movements", [])]
    return items, movements


def save(path, items, movements):
    data = {
        "version": SCHEMA_VERSION,
        "items": [items[code].to_dict() for code in sorted(items)],
        "movements": [m.to_dict() for m in movements],
    }
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, path)
