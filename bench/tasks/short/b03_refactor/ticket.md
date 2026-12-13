# Rozděl geo/all.py na moduly
Soubor `{CWD}/geo/all.py` rozděl na čtyři moduly v `{CWD}/geo/` a `all.py` smaž:
- `points.py`: `Point`, `distance`, `midpoint`
- `rects.py`: `Rect`, `rect_area`, `rect_contains`, `bbox`
- `circles.py`: `Circle`, `circle_area`, `circle_contains`, `circles_overlap`
- `wkt.py`: `to_wkt`, `from_wkt`
Pravidla: každý modul definuje PRÁVĚ vyjmenovaná jména (žádné pomocné funkce navíc), má nejvýš 45 řádků, žádné hvězdičkové importy (ani v `{CWD}/geo/__init__.py`).
`{CWD}/geo/__init__.py` musí dál vyvážet všech 13 jmen a mít `__all__` se stejným obsahem jako dnes. Chování funkcí se nemění.
Kontrolu rozvržení dělá `{CWD}/tools/check_layout.py` (NEMĚŇ ho; testy ho volají). Testy NEMĚŇ.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
