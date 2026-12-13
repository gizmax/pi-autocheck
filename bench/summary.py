#!/usr/bin/env python3
"""Compact summary of the final benchmark: Markdown tables for STUDY.md and a JSON file for charts.py.

usage: summary.py [--json results/summary.json] > results/SUMMARY.md

Reads results/final_A.jsonl and results/final_B.jsonl (whichever exist). Runs with a server outage are excluded.
Relative changes: ratio of sums of per-task means, 95 % bootstrap interval over tasks (see analyze.py).
"""
import collections, json, os, random, statistics as st, sys
from analyze import load, rel_change, tokens

HERE = os.path.dirname(os.path.abspath(__file__))
VARIANTS = ["base", "pack", "autocheck", "terminal", "hmm"]
MODELS = {"A": "Model A (35B MoE, vLLM)", "B": "Model B (35B MoE, MLX)"}
METRICS = {"turns": lambda r: r["turns"], "wall": lambda r: r["wall_s"], "out": lambda r: r.get("tok_out") or 0, "tokens": tokens}


def cell(rows, suite, mode):
    rows = [r for r in rows if r.get("suite") == suite and r.get("mode") == mode and not r.get("infra")]
    by = collections.defaultdict(list)
    for r in rows:
        by[r["variant"]].append(r)
    rng = random.Random(20261213)
    out = {}
    for v in VARIANTS:
        rs = by.get(v)
        if not rs:
            continue
        d = dict(n=len(rs), ok=sum(bool(r["ok"]) for r in rs), length_stops=sum(r.get("length_stops") or 0 for r in rs),
                 tests_changed=sum(bool(r.get("tests_changed")) for r in rs))
        for k, f in METRICS.items():
            xs = [f(r) for r in rs]
            d[k + "_mean"], d[k + "_median"], d[k + "_max"] = st.mean(xs), st.median(xs), max(xs)
            for ref in ("base", "hmm"):
                if v != ref and by.get(ref):
                    d[f"{k}_vs_{ref}"] = rel_change(rs, by[ref], f, rng)
        out[v] = d
    return out


def rel(x, digits=0):
    if not x:
        return "–"
    return f"{x[0] * 100:+.{digits}f} % ({x[1] * 100:+.0f} to {x[2] * 100:+.0f})"


def main():
    a = sys.argv[1:]
    summary = {}
    for m in MODELS:
        p = os.path.join(HERE, "results", f"final_{m}.jsonl")
        if not os.path.exists(p):
            continue
        rows = load([p])
        summary[m] = {f"{s}/{mode}": cell(rows, s, mode) for s in ("short", "long") for mode in ("ticket", "free")}
        summary[m]["_infra"] = sum(1 for r in rows if r.get("infra"))
        summary[m]["_runs"] = len(rows)
    for m, cells in summary.items():
        print(f"### {MODELS[m]}\n")
        print("| Tasks | Mode | Variant | Passed | Turns | Turns vs base (95 % CI) | Output tokens | Wall time | Wall vs base (95 % CI) |")
        print("|---|---|---|---|---|---|---|---|---|")
        for key, c in cells.items():
            if key.startswith("_"):
                continue
            s, mode = key.split("/")
            for v in VARIANTS:
                d = c.get(v)
                if not d:
                    continue
                name = f"**{v}**" if v == "autocheck" else v
                print(f"| {s} | {mode} | {name} | {d['ok']}/{d['n']} | {d['turns_mean']:.1f} | {rel(d.get('turns_vs_base'))} | "
                      f"{d['out_mean']:.0f} | {d['wall_mean']:.0f} s | {rel(d.get('wall_vs_base'))} |")
        print(f"\n{cells['_runs']} runs recorded, {cells['_infra']} of them hit a server outage and are excluded.\n")
    print("### autocheck against hmm, directly\n")
    print("| Model | Tasks | Mode | Turns | Output tokens | Wall time |")
    print("|---|---|---|---|---|---|")
    for m, cells in summary.items():
        for key, c in cells.items():
            d = (c.get("autocheck") if not key.startswith("_") else None)
            if d and "turns_vs_hmm" in d:
                s, mode = key.split("/")
                print(f"| {m} | {s} | {mode} | {rel(d['turns_vs_hmm'])} | {rel(d['out_vs_hmm'])} | {rel(d['wall_vs_hmm'])} |")
    if "--json" in a:
        json.dump(summary, open(a[a.index("--json") + 1], "w"), indent=1)


if __name__ == "__main__":
    main()
