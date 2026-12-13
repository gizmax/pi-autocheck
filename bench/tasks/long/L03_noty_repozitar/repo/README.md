# noty

Poznámky se štítky v jednom JSON souboru.

    python3 -m noty --file noty.json add "Koupit mléko" --tag nákup
    python3 -m noty --file noty.json list
    python3 -m noty --file noty.json search mleko

Moduly: `store.py` (soubor), `notes.py` (základní operace), `tags.py` (štítky), `search.py`,
`export.py` (Markdown, JSON, statistiky), `cli.py`. Knihovnu používají i jiné skripty – veřejné
funkce modulů `notes`, `tags`, `search`, `export` a `store` jsou stabilní rozhraní.

Testy: `python3 -m unittest discover -s tests -q`
