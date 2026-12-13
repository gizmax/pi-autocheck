# Migrace v1 → v2

Skript `migrate.py <vstupni_adresar> <vystupni_adresar>`:

users.json → users.json
- `name` rozděl na `first_name` a `last_name` (poslední slovo = příjmení; jedno slovo → `last_name` = ""); ořež a slouč vícenásobné mezery
- `email` malými písmeny; prázdný → `null`
- `tags` → seznam řetězců (prázdný řetězec → `[]`)

orders.json → orders.json
- `total` → číslo (float), desetinná čárka → tečka
- `paid` → bool (`ano` = true)
- `user` přejmenuj na `user_id`
- objednávky s neexistujícím uživatelem do výstupu nedávej a vypiš je do `rejected.json` jako seznam jejich `id`

Výstupní soubory jsou JSON v UTF-8 (`ensure_ascii=False`). Návratový kód 0; když vstupní adresář neexistuje, kód 2.
