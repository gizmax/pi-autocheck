#!/usr/bin/env python3
"""Turn benchmark result files (JSON lines, one run per line) into Markdown tables.

usage: analyze.py results.jsonl [more.jsonl ...] --variants base,hmm,autocheck [--baseline base] [--label "Model A"]
                  [--mode ticket|free] [--suite short|long] [--tasks t01,L0] [--exclude-infra] [--json out.json]

Per variant: runs, success rate, turns (mean / median / p90 / max), total tokens (mean / median),
output tokens (mean), wall time (mean / median). Against the baseline: the mean relative change computed
on per-task means (so every task weighs the same), with a 95 % bootstrap interval over tasks.
Runs that died of infrastructure (connection errors, server restarts) can be listed in an "infra" file
and are then dropped with --exclude-infra; they are always reported.
"""
import collections, json, random, statistics as st, sys


def load(paths):
    rows = []
    for p in paths:
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line:
                r = json.loads(line)
                if r.get("hung_s"):                       # seconds a run spent waiting on a hung command of the model's own that was stopped by hand
                    r["wall_s"] = round(r["wall_s"] - r["hung_s"], 1)
                rows.append(r)
    return rows


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    k = (len(xs) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def tokens(r):
    return (r.get("tok_in") or 0) + (r.get("tok_out") or 0)


def rel_change(rows_v, rows_b, key, rng, n_boot=4000):
    """Mean of per-task relative changes vs baseline, with a bootstrap CI over tasks."""
    by_v, by_b = collections.defaultdict(list), collections.defaultdict(list)
    for r in rows_v: by_v[r["task"]].append(key(r))
    for r in rows_b: by_b[r["task"]].append(key(r))
    tasks = sorted(set(by_v) & set(by_b))
    pairs = [(st.mean(by_v[t]), st.mean(by_b[t])) for t in tasks if st.mean(by_b[t]) > 0]
    if not pairs:
        return None
    point = lambda ps: sum(v for v, _ in ps) / sum(b for _, b in ps) - 1    # ratio of task-mean sums
    boots = sorted(point([pairs[rng.randrange(len(pairs))] for _ in pairs]) for _ in range(n_boot))
    return point(pairs), boots[int(0.025 * n_boot)], boots[int(0.975 * n_boot)], len(pairs)


def fmt_rel(x):
    if x is None:
        return "–"
    p, lo, hi, _ = x
    return f"{p * 100:+.0f} % ({lo * 100:+.0f} to {hi * 100:+.0f})"


def main():
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    paths = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--variants", "--baseline", "--label", "--json", "--tasks", "--mode", "--suite"))]
    rows = load(paths)
    variants = opt("--variants").split(",") if opt("--variants") else sorted({r["variant"] for r in rows})
    baseline = opt("--baseline", variants[0])
    if opt("--tasks"):
        pre = opt("--tasks").split(",")
        rows = [r for r in rows if any(r["task"].startswith(p) for p in pre)]
    if opt("--mode"): rows = [r for r in rows if r.get("mode", "ticket") == opt("--mode")]
    if opt("--suite"): rows = [r for r in rows if r.get("suite") == opt("--suite")]
    infra = [r for r in rows if r.get("infra")]
    if "--exclude-infra" in a:
        rows = [r for r in rows if not r.get("infra")]
    by = collections.defaultdict(list)
    for r in rows: by[r["variant"]].append(r)
    rng = random.Random(20261213)
    has_tokens = any((r.get("srv_ptok") is not None) for r in rows)
    out = {}
    if opt("--label"): print(f"**{opt('--label')}**\n")
    head = ["Variant", "Runs", "Passed", "Turns mean", "median", "p90", "max"]
    if has_tokens: head += ["Tokens mean", "median"]
    head += ["Output tok.", "Wall mean", "median", f"Turns vs {baseline}"]
    if has_tokens: head += [f"Tokens vs {baseline}"]
    head += [f"Wall vs {baseline}"]
    print("| " + " | ".join(head) + " |"); print("|" + "---|" * len(head))
    for v in variants:
        rs = by.get(v) or []
        if not rs: continue
        turns = [r["turns"] for r in rs]; tok = [tokens(r) for r in rs]; wall = [r["wall_s"] for r in rs]
        ok = sum(bool(r["ok"]) for r in rs)
        rt = rel_change(rs, by[baseline], lambda r: r["turns"], rng) if v != baseline else None
        rk = rel_change(rs, by[baseline], tokens, rng) if v != baseline else None
        rw = rel_change(rs, by[baseline], lambda r: r["wall_s"], rng) if v != baseline else None
        cells = [v, str(len(rs)), f"{ok}/{len(rs)}", f"{st.mean(turns):.1f}", f"{st.median(turns):g}", f"{pct(turns, .9):.0f}", str(max(turns))]
        if has_tokens: cells += [f"{st.mean(tok) / 1000:.1f}k", f"{st.median(tok) / 1000:.1f}k"]
        cells += [f"{st.mean(r.get('tok_out') or 0 for r in rs):.0f}", f"{st.mean(wall):.1f} s", f"{st.median(wall):.1f} s", fmt_rel(rt)]
        if has_tokens: cells += [fmt_rel(rk)]
        cells += [fmt_rel(rw)]
        print("| " + " | ".join(cells) + " |")
        out[v] = dict(n=len(rs), ok=ok, turns_mean=st.mean(turns), turns_median=st.median(turns), turns_p90=pct(turns, .9), turns_max=max(turns),
                      tok_mean=st.mean(tok), tok_median=st.median(tok), out_mean=st.mean(r.get("tok_out") or 0 for r in rs),
                      wall_mean=st.mean(wall), wall_median=st.median(wall), rel_turns=rt, rel_tokens=rk, rel_wall=rw)
    if infra:
        print(f"\nInfrastructure failures ({'excluded' if '--exclude-infra' in a else 'included'}): " +
              ", ".join(f"{r['variant']}/{r['task']}/r{r['rep']}" for r in infra))
    if opt("--json"):
        json.dump(out, open(opt("--json"), "w"), indent=1)


if __name__ == "__main__":
    main()
