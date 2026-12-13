"""python3 -m fakt render DOKLAD.json | csv DOKLAD.json | next-number ROK SOUBOR_S_ČÍSLY

Návratové kódy: 0 v pořádku, 2 chyba vstupu (hlášení na stderr).
"""
import sys

from .export import export_lines
from .loader import load
from .numbering import next_number
from .render import render


def main(argv=None, out=None, err=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    out = out or sys.stdout
    err = err or sys.stderr
    try:
        if len(argv) == 2 and argv[0] == "render":
            out.write(render(load(argv[1])))
        elif len(argv) == 2 and argv[0] == "csv":
            out.write(export_lines(load(argv[1])))
        elif len(argv) == 3 and argv[0] == "next-number":
            with open(argv[2], encoding="utf-8") as f:
                out.write(next_number(f.read().split(), int(argv[1])) + "\n")
        else:
            err.write("použití: fakt render|csv DOKLAD.json | fakt next-number ROK SOUBOR\n")
            return 2
    except (ValueError, OSError) as e:
        err.write(f"chyba: {e}\n")
        return 2
    return 0
