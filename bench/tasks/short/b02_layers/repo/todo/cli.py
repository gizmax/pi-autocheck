import argparse, json, sys
from .service import TodoService

def main(argv=None):
    p = argparse.ArgumentParser(prog="todo")
    p.add_argument("--db", default="todo.db")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("title")
    l = sub.add_parser("list"); l.add_argument("--open", action="store_true"); l.add_argument("--json", action="store_true")
    d = sub.add_parser("done"); d.add_argument("id", type=int)
    args = p.parse_args(argv)
    s = TodoService(args.db)
    if args.cmd == "add":
        t = s.add(args.title); print(t.id)
    elif args.cmd == "list":
        ts = s.list(only_open=args.open)
        if args.json:
            print(json.dumps([t.to_dict() for t in ts], ensure_ascii=False))
        else:
            for t in ts:
                print(f"[{'x' if t.done else ' '}] {t.id} {t.title}")
    elif args.cmd == "done":
        try:
            s.done(args.id)
        except KeyError:
            print(f"úkol {args.id} neexistuje", file=sys.stderr); return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
