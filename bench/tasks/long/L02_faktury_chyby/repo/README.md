# fakt

Výpočty nad vystavenými doklady: slevy, DPH, splatnost, číselná řada, text a CSV.

    python3 -m fakt render data/faktura.json
    python3 -m fakt csv data/faktura.json
    python3 -m fakt next-number 2026 data/cisla.txt

Co má který modul dělat, je popsané v jeho úvodním komentáři (docstringu) – to je závazné zadání.

Testy: `python3 -m unittest discover -s tests -q`
