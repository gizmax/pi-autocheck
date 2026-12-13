# Priorita úkolů napříč vrstvami
Přidej úkolům prioritu (celé číslo 1–3, 1 = nejvyšší, výchozí 2) ve všech vrstvách aplikace v `{CWD}/todo/`:
1. `{CWD}/todo/model.py` – pole `priority: int = 2` v `Task` (objeví se i v `to_dict()`).
2. `{CWD}/todo/storage.py` – sloupec `priority INTEGER NOT NULL DEFAULT 2`; `SCHEMA_VERSION = 2`; `connect()` musí existující databázi verze 1 zmigrovat (přidat sloupec, nastavit verzi 2) a nesmí spadnout při opakovaném otevření; `insert(con, title, priority=2)`; `all_tasks` vrací úkoly seřazené podle priority a pak podle id.
3. `{CWD}/todo/service.py` – `add(title, priority=2)`; priorita mimo 1–3 → `ValueError`.
4. `{CWD}/todo/cli.py` – `add --priority N` (N mimo 1–3 → návratový kód 2); textový výpis `list` ve tvaru `[ ] <id> !<priorita> <název>`.
5. `{CWD}/docs/CLI.md` – doplň `--priority` k příkazu `add`.
6. `{CWD}/CHANGELOG.md` – nová sekce `## 1.1.0` NAD `## 1.0.0` s jednou odrážkou o prioritě.
Stávající chování musí zůstat (`{CWD}/tests/test_old.py`). Testy NEMĚŇ. Jen standardní knihovna.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
