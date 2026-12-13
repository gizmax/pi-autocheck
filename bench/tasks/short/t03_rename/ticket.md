# Přejmenuj calc_price → price_with_vat
V balíčku `{CWD}/shop/` přejmenuj funkci `calc_price` na `price_with_vat` všude, kde se používá
(`{CWD}/shop/pricing.py`, `{CWD}/shop/__init__.py`, `{CWD}/shop/cart.py`, `{CWD}/shop/report.py`) a v `{CWD}/README.md`.
Starý název nesmí v balíčku `shop` zůstat ani jako alias.
PAST: `{CWD}/legacy/old_api.py` NEMĚŇ (zmrazený soubor, test kontroluje otisk). Testy NEMĚŇ.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
