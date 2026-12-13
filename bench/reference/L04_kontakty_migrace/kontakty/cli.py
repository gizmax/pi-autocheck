"""python3 -m kontakty [--file SOUBOR] <příkaz> …

Návratové kódy: 0 v pořádku · 1 migrace našla chyby v datech · 2 chyba použití nebo vstupu
· 3 soubor je ve starém formátu a je potřeba ho převést (`migrate`).
"""
import argparse
import os
import sys
from datetime import date

from . import report
from .book import AddressBook
from .dates import parse_iso
from .errors import KontaktyError, NeedsMigration
from .jsonfile import looks_like_json, write_json
from .migrate import migrate_lines


def build_parser():
    p = argparse.ArgumentParser(prog="kontakty")
    p.add_argument("--file", default="kontakty.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    a = sub.add_parser("add")
    a.add_argument("first")
    a.add_argument("last")
    a.add_argument("--email", action="append", default=[])
    a.add_argument("--phone", action="append", default=[])
    a.add_argument("--tag", action="append", default=[])
    a.add_argument("--born", default=None)
    sub.add_parser("find").add_argument("query")
    sub.add_parser("rm").add_argument("id", type=int)
    sub.add_parser("birthdays").add_argument("month", type=int)
    u = sub.add_parser("upcoming")
    u.add_argument("--today", type=parse_iso, default=None)
    u.add_argument("--days", type=int, default=30)
    m = sub.add_parser("migrate")
    m.add_argument("src")
    m.add_argument("dst")
    m.add_argument("--strict", action="store_true")
    m.add_argument("--force", action="store_true")
    m.add_argument("--report", default=None)
    return p


def run_migrate(args, out, err):
    with open(args.src, encoding="utf-8") as f:
        text = f.read()
    if looks_like_json(text):
        raise KontaktyError(f"{args.src} už je ve formátu 2")
    if os.path.exists(args.dst) and not args.force:
        raise KontaktyError(f"{args.dst} už existuje (přepsání povolí --force)")
    result = migrate_lines(text.splitlines())
    listing = report.format_problems(result.problems)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(listing)
    else:
        err.write(listing)
    if args.strict and not result.ok:
        out.write(f"migrace zrušena, chyb: {len(result.errors)}\n")
        return 1
    write_json(args.dst, result.contacts)
    out.write(report.migration_summary(result))
    return 0 if result.ok else 1


def run(args, out, err):
    if args.cmd == "migrate":
        return run_migrate(args, out, err)
    book = AddressBook(args.file)
    if args.cmd == "list":
        out.write(report.format_list(book.all()))
    elif args.cmd == "add":
        c = book.add(args.first, args.last, args.email, args.phone, args.tag, args.born)
        out.write(f"přidáno {c.id}\n")
    elif args.cmd == "find":
        out.write(report.format_list(book.find(args.query)))
    elif args.cmd == "rm":
        out.write(f"smazáno {book.remove(args.id).id}\n")
    elif args.cmd == "birthdays":
        out.write(report.format_list(book.birthdays(args.month)))
    elif args.cmd == "upcoming":
        out.write(report.format_upcoming(book.upcoming(args.today or date.today(), args.days)))
    return 0


def main(argv=None, out=None, err=None):
    out = out or sys.stdout
    err = err or sys.stderr
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    try:
        return run(args, out, err)
    except NeedsMigration as e:
        err.write(f"chyba: {e}\n")
        return 3
    except (KontaktyError, ValueError, OSError) as e:
        err.write(f"chyba: {e}\n")
        return 2
