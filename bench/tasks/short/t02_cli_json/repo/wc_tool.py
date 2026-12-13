#!/usr/bin/env python3
import argparse, sys

def count(path):
    with open(path, encoding="utf-8") as f:
        data = f.read()
    return {"lines": data.count("\n"), "words": len(data.split()), "chars": len(data)}

def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("files", nargs="+")
    a = p.parse_args(argv)
    for path in a.files:
        c = count(path)
        print(f"{c['lines']} {c['words']} {c['chars']} {path}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
