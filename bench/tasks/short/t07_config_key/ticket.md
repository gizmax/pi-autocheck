# Nový konfigurační klíč timeout_s
Přidej klíč `timeout_s` (celé číslo, výchozí 30):
1. `{CWD}/app/defaults.py` – výchozí hodnota.
2. `{CWD}/app/config.py` – proměnná prostředí `APP_TIMEOUT_S`; hodnota musí být celé číslo ≥ 1, jinak `ValueError`.
3. `{CWD}/docs/CONFIG.md` – nový řádek tabulky ve stejném formátu: `| timeout_s | 30 | APP_TIMEOUT_S |`.
4. `{CWD}/config.example.json` – přidej `"timeout_s": 30` (soubor musí zůstat platný JSON, ostatní klíče beze změny).
Testy v `{CWD}/tests/test_config.py` NEMĚŇ.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
