#!/usr/bin/env python3
import sys
from pipe.parse import parse_lines, ParseError
from pipe.normalize import normalize
from pipe.aggregate import aggregate
from pipe.report import render

def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        with open(argv[0], encoding="utf-8") as f:
            recs = parse_lines(f.readlines())
    except ParseError as e:
        print(f"chyba vstupu: {e}", file=sys.stderr)
        return 3
    sys.stdout.write(render(aggregate(normalize(recs))))
    return 0

if __name__ == "__main__":
    sys.exit(main())
