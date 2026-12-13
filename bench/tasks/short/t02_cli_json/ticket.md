# wc_tool: přepínače --json a --total, chybějící soubor
Uprav `{CWD}/wc_tool.py`:
1. `--json` vypíše jeden JSON objekt `{"files": [{"path", "lines", "words", "chars"}...], "total": {"lines", "words", "chars"}}` místo textových řádků.
2. `--total` (bez --json) přidá na konec řádek `<lines> <words> <chars> total`.
3. Neexistující soubor: hláška se jménem souboru na stderr a návratový kód 2 (žádný traceback).
Testy v `{CWD}/tests/test_cli.py` NEMĚŇ.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
