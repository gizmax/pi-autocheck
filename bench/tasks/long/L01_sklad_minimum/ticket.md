# Minimální zásoba a kategorie položek napříč vrstvami
Sklad v `{CWD}/sklad/` eviduje u položky jen počet kusů a cenu. Skladníci potřebují u každé položky **minimální zásobu** a **kategorii** a přehled toho, co je pod minimem. Doplň to do všech vrstev aplikace (import → model → úložiště → operace → výpisy → příkazová řádka); rozvržení popisuje `{CWD}/README.md`. Nejdřív si projdi stávající kód a testy.

Co má po úpravě platit:

**Model a kontroly hodnot**
- `Item` má nová pole `min_qty` (celé číslo ≥ 0, výchozí 0) a `category` (výchozí `"ostatni"`) – v tomto pořadí za `price`; obě jsou i v `to_dict()`.
- `Item.is_low` je pravda, když je kusů méně než minimum; `Item.deficit` je počet kusů chybějících do minima (0, když nechybí nic).
- Kategorie se před uložením ořízne a převede na malá písmena. Platná je z malých písmen bez diakritiky, číslic, `_` a `-` a začíná písmenem nebo číslicí; neuvedená nebo prázdná znamená `ostatni`. Neplatná kategorie nebo neplatné minimum (záporné, necelé číslo) → `ValidationError`.

**Import**
- Řádek importu smí mít nepovinné páté pole (minimum) a šesté pole (kategorie): `KÓD;název;ks;cena[;minimum[;kategorie]]`. Prázdné pole znamená „neuvedeno“. Vadná hodnota nebo víc než šest polí → `ParseError` se správným číslem řádku.
- `Inventory.import_lines`: u položky, která už na skladě je, se minimum a kategorie změní jen tehdy, když je řádek importu uvádí; jinak zůstanou, jak byly. Ostatní pravidla importu se nemění.

**Úložiště**
- Soubor má nově verzi 2 (`storage.SCHEMA_VERSION == 2`) a položky v něm nesou `min_qty` a `category`.
- Soubor verze 1 se musí dát dál otevřít (položky dostanou výchozí hodnoty). Samotné čtení soubor nepřepisuje; první změna ho uloží už jako verzi 2 a zachová zaznamenané pohyby. Verze vyšší než 2 → `StorageError`.

**Operace (`Inventory`)**
- `add_item(code, name, qty=0, price=0.0, min_qty=0, category=None)`
- `set_min(code, min_qty)` nastaví minimum, uloží a vrátí položku (neznámý kód → `NotFound`).
- `all(category=None)` umí vrátit jen položky jedné kategorie (název kategorie se normalizuje stejně jako jinde).
- `low_stock(category=None)` vrací položky pod minimem: největší schodek první, při shodě podle kódu.
- `categories()` vrací `{kategorie: {"items": počet položek, "qty": součet kusů, "value": hodnota zásob, "low": počet položek pod minimem}}`.

**Výpisy (`report.py`)**
- `render_table`: hlavička i závěrečný souhrnný řádek zůstávají (hlavičku rozšiř). Řádek položky má – po rozdělení podle mezer – tyto sloupce: příznak (`!` pod minimem, jinak `.`), kód, název, kusy, minimum, cena, hodnota, kategorie. Cena a hodnota na dvě desetinná místa.
- `render_low(items)`: jeden řádek na položku ve tvaru `<kód> <název>: <kusy>/<minimum>, chybí <schodek>`; pro prázdný seznam jediný řádek `vše nad minimem`.

**Příkazová řádka**
- `add … --min N --category K`; `list --category K`; `list --json` obsahuje u položek i `min_qty` a `category`.
- `setmin KÓD N` vypíše `<KÓD>: minimum <N>`.
- `low [--category K] [--json]` vypíše položky pod minimem (text jako `render_low`; s `--json` pole objektů jako u `list --json`, každý navíc s klíčem `deficit`). Návratový kód je 1, pokud je aspoň jedna položka pod minimem, jinak 0 – aby šel příkaz použít v hlídacím skriptu.
- `categories` vypíše abecedně jeden řádek na kategorii: `<kategorie>: položek N, kusů N, hodnota X.XX, pod minimem N`.
- Chyby se hlásí jako dosud (návratový kód 2, `chyba: …` na stderr).

Stávající chování musí zůstat (`{CWD}/tests/test_old.py`). Testy NEMĚŇ. Jen standardní knihovna.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
