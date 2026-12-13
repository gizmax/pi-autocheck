# Napiš report.sh
Vytvoř spustitelný bash skript `{CWD}/report.sh [--clean] <adresar>`:
- pro každý soubor `app-*.log` v adresáři (abecedně) vypiš `<soubor> ERROR=<n> WARN=<n>`
- pak `TOTAL ERROR=<n> WARN=<n>`
- pak `TOP <nejčastější text chyby> (<počet>)` – text chyby je vše za slovem `ERROR ` na řádku
- `--clean` navíc smaže v adresáři soubory `*.tmp` (nic jiného)
- neexistující adresář → návratový kód 1
Ukázková data: `{CWD}/logs/`. Musí běžet v macOS bash 3.2 (žádné asociativní pole). Testy v `{CWD}/tests/test_report.py` NEMĚŇ.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
