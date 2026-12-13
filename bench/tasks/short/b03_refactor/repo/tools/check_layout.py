#!/usr/bin/env python3
"""Kontrola rozvržení balíčku geo po refaktoru. Návratový kód 0 = v pořádku."""
import ast, os, sys
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "geo")
WANT = {"points.py": {"Point", "distance", "midpoint"}, "rects.py": {"Rect", "rect_area", "rect_contains", "bbox"},
        "circles.py": {"Circle", "circle_area", "circle_contains", "circles_overlap"}, "wkt.py": {"to_wkt", "from_wkt"}}
bad = []
if os.path.exists(os.path.join(ROOT, "all.py")): bad.append("geo/all.py má být smazán")
for fn, names in WANT.items():
    p = os.path.join(ROOT, fn)
    if not os.path.exists(p): bad.append(f"chybí geo/{fn}"); continue
    tree = ast.parse(open(p, encoding="utf-8").read())
    defined = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    if defined != names: bad.append(f"geo/{fn}: definuje {sorted(defined)}, má {sorted(names)}")
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names): bad.append(f"geo/{fn}: hvězdičkový import")
    if len(open(p, encoding="utf-8").read().splitlines()) > 45: bad.append(f"geo/{fn}: víc než 45 řádků")
init = open(os.path.join(ROOT, "__init__.py"), encoding="utf-8").read()
if "import *" in init: bad.append("geo/__init__.py: hvězdičkový import")
print("\n".join(bad) or "rozvržení OK"); sys.exit(1 if bad else 0)
