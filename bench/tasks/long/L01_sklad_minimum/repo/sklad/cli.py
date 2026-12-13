"""Příkazová řádka: python3 -m sklad [--db SOUBOR] <příkaz> …

Návratové kódy: 0 = v pořádku, 2 = chyba (hlášení `chyba: …` na stderr).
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

    for name in ("in", "out"):
        m = sub.add_parser(name, help="příjem" if name == "in" else "výdej")
        m.add_argument("code")
        m.add_argument("n", type=int)
        m.add_argument("--note", default="")

    i = sub.add_parser("import", help="import ze souboru")
    i.add_argument("file")

    ls = sub.add_parser("list", help="výpis položek")
    ls.add_argument("--json", action="store_true")

    sub.add_parser("value", help="celková hodnota skladu")
    return p


def run(args, out):
    inv = Inventory(args.db)
    if args.cmd == "add":
        it = inv.add_item(args.code, args.name, args.qty, args.price)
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
        items = inv.all()
        out.write(report.render_json(items) if args.json else report.render_table(items))
    elif args.cmd == "value":
        out.write(f"{inv.total_value():.2f}\n")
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
