# Oprav pipeline objednávek
Pipeline `{CWD}/run_pipeline.py` má čtyři fáze v `{CWD}/pipe/` (`parse.py`, `normalize.py`, `aggregate.py`, `report.py`).
Každá fáze má v docstringu popsané chování. Fáze 1–3 se od docstringu a od testů odchylují (dohromady několik chyb), fáze 4 (`report.py`) je v pořádku a NESMÍ se měnit.
Doplňující požadavky, které v docstringu chybí a testy je vyžadují:
- `parse.py`: číslo řádku v `ParseError` je počítané od 1 a počítají se i přeskočené řádky; cena smí mít desetinnou čárku.
- `normalize.py`: `price_czk` je cena za CELÝ řádek (kusy × cena za kus × kurz), zaokrouhlená na 2 místa.
Oprav fáze 1–3 tak, aby prošly všechny testy v `{CWD}/tests/`. Testy ani data v `{CWD}/data/` NEMĚŇ.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
