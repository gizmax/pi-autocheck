#!/usr/bin/env python3
"""Assembles STUDY.md from docs/study_parts/*.md and the generated result tables.

usage: python3 docs/build_study.py            (run bench/summary.py and bench/charts.py first)

A line of the form  <!-- include: bench/results/SUMMARY.md -->  is replaced by that file.
The prose is hand-written; bench/claims.py prints the counts it states so they can be checked.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTS = ["summary", "results", "method", "lessons", "failures", "iteration", "exploration", "guide", "limits", "reproduce"]


def main():
    out = []
    for name in PARTS:
        p = os.path.join(ROOT, "docs", "study_parts", name + ".md")
        if not os.path.exists(p):
            sys.exit(f"missing part: {p}")
        text = open(p).read().strip()

        def include(m):
            return open(os.path.join(ROOT, m.group(1))).read().strip()

        out.append(re.sub(r"^<!-- include: (\S+) -->$", include, text, flags=re.M))
    doc = "\n\n".join(out) + "\n"
    open(os.path.join(ROOT, "STUDY.md"), "w").write(doc)
    left = re.findall(r"TODO[^\n]*", doc)
    print(f"STUDY.md: {len(doc.split())} words, {doc.count(chr(10))} lines" + (f"; {len(left)} TODO left" if left else ""))
    for t in left:
        print("  " + t[:100])


if __name__ == "__main__":
    main()
