# Oprav tři chyby v lib/
V `{CWD}/lib/paging.py`, `{CWD}/lib/dates.py` a `{CWD}/lib/money.py` je v každém jedna nebo dvě chyby proti docstringu.
Oprav je tak, aby prošly testy v `{CWD}/tests/test_lib.py`. Testy NEMĚŇ, signatury funkcí zachovej.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
