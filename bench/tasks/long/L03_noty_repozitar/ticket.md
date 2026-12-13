# Úložiště poznámek jako objekt – refaktoring se zachováním kompatibility
Knihovna `{CWD}/noty/` všude předává cestu k JSON souboru a každá funkce si soubor sama čte a zapisuje přes `noty.store.load_notes` / `save_notes`. Proto nejde testovat bez disku ani připojit jiné úložiště a některé operace čtou soubor zbytečně víckrát. Zaveď úložiště jako objekt a převeď na něj celou knihovnu. Knihovnu ale používají i starší skripty, které předávají cestu – ty musí fungovat dál.

Co má po úpravě platit:

1. **Nový modul `{CWD}/noty/repo.py`**
   - Úložištěm je jakýkoli objekt s metodami `load()` (vrátí seznam `Note`) a `save(notes)`; nemusí z ničeho dědit.
   - `FileRepository(path)` – JSON soubor ve stejném formátu a se stejným chováním jako dosud (chybějící soubor = prázdný seznam, poškozený → `StoreError`, zápis přes dočasný soubor, po kterém nic nezůstane). `path` smí být `str` i `pathlib.Path`.
   - `MemoryRepository(notes=())` – úložiště v paměti. Je izolované: jeho obsah nezmění pozdější úpravy seznamu předaného konstruktoru, objektů vrácených z `load()` ani objektů předaných do `save()`.
   - `as_repo(x)` – úložiště vrátí beze změny; cestu (`str` nebo `os.PathLike`) zabalí do `FileRepository` a ohlásí `DeprecationWarning`; cokoli jiného → `TypeError`.
2. **Nové rozhraní knihovny.** Všechny veřejné funkce modulů `notes`, `tags`, `search` a `export` berou jako první parametr úložiště místo cesty. Jejich chování a návratové hodnoty se nemění.
3. **Zpětná kompatibilita.** Dostane-li funkce místo úložiště cestu, pracuje jako dřív a ohlásí právě jedno `DeprecationWarning`, které ukazuje na řádek volajícího kódu (ne dovnitř knihovny). `store.load_notes(path)` a `store.save_notes(path, notes)` zůstávají, fungují stejně a také hlásí právě jedno takové varování.
4. **Kázeň čtení a zápisu.** Čtecí funkce zavolají `load()` právě jednou a `save()` nikdy. Měnící funkce zavolají `load()` právě jednou a `save()` nejvýš jednou – a vůbec ne, pokud se obsah nezměnil (připnutí už připnuté poznámky, přidání štítku, který poznámka už má, odebrání štítku, který nemá, přejmenování štítku, který nikdo nepoužívá, úprava na stejné hodnoty…) nebo pokud operace skončila výjimkou.
5. **Uvnitř balíku.** Soubory otevírá (`open`) jen `repo.py`. Žádný modul kromě `store.py` nepoužívá jména `store`, `load_notes` ani `save_notes`. Příkazová řádka (`cli.py`) jede přes nové rozhraní, nevyvolá žádné `DeprecationWarning` a její výstupy se nemění.

Dosavadní chování hlídá `{CWD}/tests/test_paths.py`, nové požadavky `{CWD}/tests/test_repo.py`. Testy NEMĚŇ (ani `tests/helpers.py`). Jen standardní knihovna.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
