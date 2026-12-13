# Migrace adresáře na formát 2 (JSON) s kontrolou dat
Adresář v `{CWD}/kontakty/` ukládá kontakty do textového souboru (formát 1, viz `{CWD}/kontakty/textfile.py`), který nikdy nic nekontroloval – ukázka je v `{CWD}/data/kontakty.txt`. Přecházíme na **formát 2 (JSON)** s víc e-maily a telefony na kontakt a s ověřenými daty. Aplikace má nově pracovat jen s formátem 2 a starý soubor umět převést příkazem `migrate`, který vadné řádky nahlásí.

**Formát 2 a model**
- Soubor: `{"format": 2, "contacts": [ … ]}`; kontakt má právě klíče `id`, `first`, `last`, `emails`, `phones`, `tags`, `born` (v tomto pořadí).
- `kontakty.model.Contact` má stejně pojmenovaná pole (lze ho vytvořit pojmenovanými parametry), `to_dict()` a vlastnost `full_name` („Jméno Příjmení“, bez mezery navíc, když jméno chybí).
- Platný kontakt: `id` kladné celé číslo; `last` neprázdné (`first` prázdné být smí); `emails` a `phones` jsou seznamy bez duplicit v normalizovaném tvaru podle `emails.normalize_email` a `phones.normalize_phone`; `tags` malými písmeny, seřazené, bez duplicit; `born` je `"RRRR-MM-DD"` (existující den) nebo `null`.

**Nový modul `{CWD}/kontakty/jsonfile.py`**
- `write_json(path, contacts)` zapisuje deterministicky: kontakty podle `id`, odsazení 2 mezery, diakritika čitelně (neescapovaná), na konci nový řádek, žádné pomocné soubory po zápisu nezůstanou. Stejný adresář dá vždy bajt po bajtu stejný soubor.
- `read_json(path)` vrátí seznam `Contact`; chybějící soubor = prázdný seznam. Čtení je přísné: jiný `format`, chybějící části, neplatný JSON, kontakt s chybějícím nebo přebytečným klíčem, neplatný kontakt (viz výše) nebo opakované `id` → `FormatError`.

**Nový modul `{CWD}/kontakty/migrate.py`**
- `migrate_lines(lines)` vrátí výsledek s atributy `contacts` (převedené kontakty podle `id`), `problems`, `skipped` (počet nepřevedených řádků), `errors` a `warnings` (problémy podle závažnosti) a `ok` (pravda, když není žádná chyba). Problém má `lineno` (od 1, počítají se i prázdné a komentářové řádky), `severity` (`"error"` / `"warning"`), `code` a neprázdný popis `message`.
- Hlásí se **všechny** problémy řádku, ne jen první; pořadí: podle řádku a na řádku v pořadí polí. Řádek s aspoň jednou chybou se nepřevede.
- Pravidla převodu a kódy chyb:
  - jiný počet polí než 6 → `fields` (nic dalšího se u řádku nehlásí)
  - `id` musí být kladné celé číslo → jinak `id`; id, které už má některý dříve PŘEVEDENÝ řádek → `duplicate-id`
  - jméno: `Příjmení, Jméno` (s čárkou), jinak je příjmením poslední slovo a zbytek jménem; jediné slovo je příjmení; vícenásobné mezery se slučují; prázdné → `name`
  - e-maily a telefony: v poli jich může být víc, oddělených čárkou nebo středníkem; normalizují se, duplicity (po normalizaci) se vypustí, pořadí zůstává; neplatná hodnota → `email` resp. `phone` (jeden problém na pole)
  - štítky (oddělené čárkou): oříznout, malá písmena, prázdné vypustit, seřadit, bez duplicit
  - narození: prázdné → `None`; `RRRRMMDD` nebo `D. M. RRRR` (mezery nepovinné) → `RRRR-MM-DD`; jiný tvar nebo neexistující den → `born`
  - převedený kontakt bez e-mailu i telefonu → varování `no-contact` (převodu nebrání; u nepřevedených řádků se nehlásí)

**Adresář, výpisy a příkazová řádka**
- `AddressBook` čte a zapisuje formát 2. Nad souborem ve formátu 1 vyhodí `errors.NeedsMigration` (podtřída `FormatError`) a soubor nezmění.
- `AddressBook.add(first, last, emails=(), phones=(), tags=(), born=None)` hodnoty normalizuje stejně jako migrace a neplatné odmítne (`ValueError`, nic se neuloží). `all()` řadí podle příjmení, jména a id. `find`, `birthdays` a `upcoming` se chovají jako dosud, jen nad novými poli (hledá se v celém jménu a ve všech e-mailech, telefonech a štítcích).
- Výpis kontaktu: `<id>: <Jméno Příjmení> <e1, e2> tel. <t1, t2> [štítky] *RRRR-MM-DD` – e-maily v jedněch lomených závorkách, telefony přes `phones.format_phone`, prázdné části se vynechají.
- `add JMÉNO PŘÍJMENÍ [--email E]… [--phone P]… [--tag T]… [--born RRRR-MM-DD]` (volby `--email`, `--phone`, `--tag` lze opakovat).
- `migrate ZDROJ CÍL [--strict] [--force] [--report SOUBOR]`:
  - zdroj se nikdy nemění;
  - problémy se vypíšou po jednom na řádek jako `<řádek><TAB><error|warning><TAB><kód><TAB><popis>` – na stderr, nebo s `--report` do daného souboru (a na stderr pak nic);
  - bez `--strict` se do cíle zapíšou převedené kontakty, na stdout jde `převedeno N, přeskočeno M, varování W` a návratový kód je 0 (žádná chyba) nebo 1 (některé řádky přeskočeny);
  - s `--strict` se při jakékoli chybě nezapíše nic (cíl nevznikne ani se nezmění), návratový kód 1 a hlášení na stdout nezačíná slovem „převedeno“; samotná varování nevadí;
  - existující cíl se bez `--force` nepřepíše → návratový kód 2; chybějící zdroj nebo zdroj, který už je ve formátu 2 → návratový kód 2.
- Ostatní příkazy nad souborem ve formátu 1 skončí návratovým kódem 3, nic nevypíšou na stdout, na stderr zmíní příkaz `migrate` a soubor nezmění. Ostatní chyby jako dosud (kód 2).

Pomocné moduly (`phones.py`, `emails.py`, `dates.py`, `query.py`, `text.py`, `textfile.py`) jsou v pořádku a jejich chování hlídá `{CWD}/tests/test_basics.py`. Testy NEMĚŇ. Jen standardní knihovna.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
