"""python3 -m kontakty [--file SOUBOR] <příkaz> …

Návratové kódy: 0 v pořádku · 2 chyba použití nebo vstupu.
"""
import argparse
import sys
from datetime import date

from . import report
from .book import AddressBook
from .dates import parse_iso
from .errors import KontaktyError


def build_parser():
    p = argparse.ArgumentParser(prog="kontakty")
    p.add_argument("--file", default="kontakty.txt")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    a = sub.add_parser("add")
    a.add_argument("name")
    a.add_argument("--email", default="")
    a.add_argument("--phone", default="")
    a.add_argument("--tag", action="append", default=[])
    sub.add_parser("find").add_argument("query")
    sub.add_parser("rm").add_argument("id", type=int)
    sub.add_parser("birthdays").add_argument("month", type=int)
    u = sub.add_parser("upcoming")
    u.add_argument("--today", type=parse_iso, default=None)
    u.add_argument("--days", type=int, default=30)
    return p


def run(args, out, err):
    book = AddressBook(args.file)
    if args.cmd == "list":
        out.write(report.format_list(book.all()))
    elif args.cmd == "add":
        c = book.add(args.name, args.email, args.phone, args.tag)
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
    except (KontaktyError, ValueError, OSError) as e:
        err.write(f"chyba: {e}\n")
        return 2
