"""python3 -m noty [--file SOUBOR] <příkaz> …

Návratové kódy: 0 v pořádku, 2 chyba (hlášení `chyba: …` na stderr).
"""
import argparse
import sys

from . import export, notes, search, tags
from .errors import NotyError
from .render import note_detail, note_line, stats_line
from .repo import FileRepository


def build_parser():
    p = argparse.ArgumentParser(prog="noty")
    p.add_argument("--file", default="noty.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("title")
    a.add_argument("--body", default="")
    a.add_argument("--tag", action="append", default=[])
    a.add_argument("--date", default=None)
    sub.add_parser("list")
    for name in ("show", "rm", "pin", "unpin"):
        sub.add_parser(name).add_argument("id", type=int)
    e = sub.add_parser("edit")
    e.add_argument("id", type=int)
    e.add_argument("--title", default=None)
    e.add_argument("--body", default=None)
    for name in ("tag", "untag"):
        t = sub.add_parser(name)
        t.add_argument("id", type=int)
        t.add_argument("tag")
    sub.add_parser("tags")
    r = sub.add_parser("rename-tag")
    r.add_argument("old")
    r.add_argument("new")
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--tag", default=None)
    x = sub.add_parser("export")
    x.add_argument("--format", choices=["md", "json"], default="md")
    sub.add_parser("stats")
    return p


def run(args, out):
    path = FileRepository(args.file)
    if args.cmd == "add":
        note = notes.add_note(path, args.title, args.body, args.tag, today=args.date)
        out.write(f"přidáno {note.id}\n")
    elif args.cmd == "list":
        for note in notes.list_notes(path):
            out.write(note_line(note))
    elif args.cmd == "show":
        out.write(note_detail(notes.get_note(path, args.id)))
    elif args.cmd == "rm":
        out.write(f"smazáno {notes.delete_note(path, args.id).id}\n")
    elif args.cmd in ("pin", "unpin"):
        notes.pin_note(path, args.id, args.cmd == "pin")
    elif args.cmd == "edit":
        notes.edit_note(path, args.id, args.title, args.body)
    elif args.cmd == "tag":
        tags.add_tag(path, args.id, args.tag)
    elif args.cmd == "untag":
        tags.remove_tag(path, args.id, args.tag)
    elif args.cmd == "tags":
        for tag, count in tags.tag_counts(path).items():
            out.write(f"{tag} {count}\n")
    elif args.cmd == "rename-tag":
        out.write(f"změněno {tags.rename_tag(path, args.old, args.new)}\n")
    elif args.cmd == "search":
        for note in search.search(path, args.query, args.tag):
            out.write(note_line(note))
    elif args.cmd == "export":
        out.write(export.export_json(path) if args.format == "json" else export.export_markdown(path))
    elif args.cmd == "stats":
        out.write(stats_line(export.stats(path)))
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
    except (NotyError, ValueError, OSError) as e:
        err.write(f"chyba: {e}\n")
        return 2
