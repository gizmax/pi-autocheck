# sklad

Malá evidence skladu v jednom JSON souboru. Jen standardní knihovna Pythonu 3.

    python3 -m sklad --db sklad.json add NA-001 kladivo --qty 4 --price 199
    python3 -m sklad --db sklad.json import data/import.txt
    python3 -m sklad --db sklad.json list

Vrstvy: `parser.py` (text → záznamy) → `model.py` → `storage.py` (JSON) → `service.py` (operace)
→ `report.py` (výpisy) → `cli.py`. Kontroly hodnot jsou ve `validate.py`, výjimky v `errors.py`.

Testy: `python3 -m unittest discover -s tests -q`
