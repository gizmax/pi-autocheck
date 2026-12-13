# kontakty

Firemní adresář v jednom souboru.

    python3 -m kontakty --file data/kontakty.txt list
    python3 -m kontakty --file data/kontakty.txt find novak

Moduly: `textfile.py` (textový formát 1), `model.py`, `book.py` (operace), `report.py` (výpisy),
`cli.py`, pomocné `phones.py` a `emails.py` (normalizace a kontrola), `errors.py`.

Testy: `python3 -m unittest discover -s tests -q`
