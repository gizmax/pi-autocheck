# Implementuj parse_cz_date
V `{CWD}/czdate.py` implementuj `parse_cz_date(s) -> datetime.date`:
- číselný tvar `D. M. RRRR` s mezerami i bez (`12. 10. 2026`, `1.2.2025`)
- měsíc slovem ve 2. pádě (`3. března 2024`), bez ohledu na velikost písmen
- volitelný název dne v týdnu na začátku (`pátek 11. prosince 2026`)
- cokoli neplatného (neexistující datum, neznámý měsíc, prázdný řetězec) → `ValueError`
Jen standardní knihovna. Testy v `{CWD}/tests/test_czdate.py` NEMĚŇ.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
