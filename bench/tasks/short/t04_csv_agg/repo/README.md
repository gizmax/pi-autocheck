# agg

`aggregate(path)` načte CSV se sloupci `datum,kategorie,castka,mena` (hlavička na 1. řádku, oddělovač čárka).

- řádky s prázdnou nebo nečíselnou částkou přeskoč a započítej do `skipped`
- částka může mít desetinnou čárku v uvozovkách (`"12,50"`) nebo tečku
- kategorie normalizuj: ořež mezery, malá písmena
- vrať slovník `{"by_category": {kat: {mena: soucet}}, "skipped": n, "rows": pocet_platnych}`
- součty zaokrouhli na 2 desetinná místa
