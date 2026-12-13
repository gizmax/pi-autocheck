"""Příkazová řádka: python3 -m sklad [--db SOUBOR] <příkaz> …

Návratové kódy: 0 = v pořádku, 2 = chyba (hlášení `chyba: …` na stderr),
příkaz `low` navíc vrací 1, pokud je aspoň jedna položka pod minimem.
"""
import argparse
import sys

from . import report
from .errors import SkladError
from .service import Inventory


def build_parser():
    p = argparse.ArgumentParser(prog="sklad")
    p.add_argument("--db", default="sklad.json", help="soubor skladu")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="nová položka")
    a.add_argument("code")
    a.add_argument("name")
    a.add_argument("--qty", type=int, default=0)
    a.add_argument("--price", type=float, default=0.0)
    a.add_argument("--min", type=int, default=0, dest="min_qty")
    a.add_argument("--category", default=None)

    for name in ("in", "out"):
        m = sub.add_parser(name, help="příjem" if name == "in" else "výdej")
        m.add_argument("code")
        m.add_argument("n", type=int)
        m.add_argument("--note", default="")

    i = sub.add_parser("import", help="import ze souboru")
    i.add_argument("file")

    ls = sub.add_parser("list", help="výpis položek")
    ls.add_argument("--json", action="store_true")
    ls.add_argument("--category", default=None)

    sub.add_parser("value", help="celková hodnota skladu")

    lo = sub.add_parser("low", help="položky pod minimem")
    lo.add_argument("--json", action="store_true")
    lo.add_argument("--category", default=None)

    sm = sub.add_parser("setmin", help="nastaví minimum položky")
    sm.add_argument("code")
    sm.add_argument("n", type=int)

    sub.add_parser("categories", help="souhrn po kategoriích")
    return p


def run(args, out):
    inv = Inventory(args.db)
    if args.cmd == "add":
        it = inv.add_item(args.code, args.name, args.qty, args.price, args.min_qty, args.category)
        out.write(f"přidáno {it.code}\n")
    elif args.cmd == "in":
        it = inv.receive(args.code, args.n, args.note)
        out.write(f"{it.code}: {it.qty} ks\n")
    elif args.cmd == "out":
        it = inv.issue(args.code, args.n, args.note)
        out.write(f"{it.code}: {it.qty} ks\n")
    elif args.cmd == "import":
        with open(args.file, encoding="utf-8") as f:
            added, updated = inv.import_lines(f.readlines())
        out.write(f"import: přidáno {added}, aktualizováno {updated}\n")
    elif args.cmd == "list":
        items = inv.all(args.category)
        out.write(report.render_json(items) if args.json else report.render_table(items))
    elif args.cmd == "value":
        out.write(f"{inv.total_value():.2f}\n")
    elif args.cmd == "low":
        items = inv.low_stock(args.category)
        out.write(report.render_low_json(items) if args.json else report.render_low(items))
        return 1 if items else 0
    elif args.cmd == "setmin":
        it = inv.set_min(args.code, args.n)
        out.write(f"{it.code}: minimum {it.min_qty}\n")
    elif args.cmd == "categories":
        out.write(report.render_categories(inv.categories()))
    return 0


def main(argv=None, out=None, err=None):
    out = out or sys.stdout
    err = err or sys.stderr
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    try:
        return run(args, out)
    except (SkladError, OSError) as e:
        err.write(f"chyba: {e}\n")
        return 2
