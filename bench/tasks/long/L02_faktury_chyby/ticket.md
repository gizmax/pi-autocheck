# Oprav chybné výpočty a výstupy faktur
Balík `{CWD}/fakt/` počítá vystavené doklady: slevy, DPH, splatnost, číselnou řadu, textovou podobu a export do CSV. Účetní hlásí, že výstupy nesedí – splatnost kolem svátků vychází na nepracovní den, v DPH a ve slevách se ztrácejí haléře, číselná řada vydala už použité číslo, dobropisy se tisknou rozbitě a exportované CSV nejde vždy načíst.

V kódu je **šest nezávislých chyb, každá v jiném modulu**. Najdi je a oprav.

Pravidla:
- Závazným zadáním je úvodní komentář (docstring) každého modulu. Kde se kód s komentářem rozchází, platí komentář.
- Chybu oprav tam, kde vzniká – ne obcházením ve volajícím kódu. Názvy a parametry veřejných funkcí neměň.
- Ne všechny moduly jsou vadné; do správného kódu nezasahuj.
- Soubory v `{CWD}/data/` jsou správně a nemění se.
- Testy NEMĚŇ. Jen standardní knihovna.

Postupuj od selhávajících testů: některé míří na jeden modul (`{CWD}/tests/test_units.py`), jiné kontrolují celé doklady (`{CWD}/tests/test_documents.py`) a projde jimi až souhra všech oprav.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
