# Oprav slugify
Soubor `{CWD}/textutil/slug.py` obsahuje funkci `slugify`. Testy v `{CWD}/tests/test_slug.py` neprocházejí.
Oprav `slugify` tak, aby: odstranila diakritiku (ř→r, ů→u…), nevracela pomlčky na začátku a na konci a pro vstup bez písmen/číslic vrátila prázdný řetězec.
Testy NEMĚŇ. Jen standardní knihovna.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
