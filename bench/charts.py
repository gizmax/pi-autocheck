#!/usr/bin/env python3
"""Draw the study's figures as dependency-free SVG from results/summary.json (made by summary.py).

usage: charts.py [--labels my_labels.json] [--css-vars] [--out ../docs]

Two figures, same layout: relative change against the unassisted baseline, with the 95 % bootstrap interval,
one panel per model x task suite x mode. fig_turns.svg = model turns, fig_wall.svg = wall time.
The variant the study is about (autocheck) is drawn in the accent colour, the others in grey; names are on the axis.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
VARIANTS = ["pack", "autocheck", "terminal", "hmm"]
T = {
    "en": {"turns": "Model turns per task, change against the unassisted baseline", "wall": "Wall time per task, change against the unassisted baseline",
           "sub": "Point = ratio of per-task means; line = 95 % bootstrap interval over tasks. Left of zero = fewer / faster.",
           "A": "Model A · 35B MoE served by vLLM", "B": "Model B · 35B MoE served by MLX", "short": "13 short tasks", "long": "4 long tasks",
           "ticket": "check given in the prompt", "free": "no check in the prompt", "runs": "runs per variant",
           "names": {"pack": "pack only", "autocheck": "autocheck", "terminal": "terminal only", "hmm": "HarnessMM"}, "nodata": "not measured"},
}
INK, INK2, GRID, SURF, ACCENT, GREY = "#191919", "#666666", "#e4e4e4", "#ffffff", "#257de0", "#8a8a8a"
FONT = "'Helvetica Neue', Helvetica, Arial, sans-serif"


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;")


def figure(summary, metric, t, css_vars=False):
    """css_vars=True: colours come from the embedding page's CSS variables (for inline use in a themed HTML page)."""
    global INK, INK2, GRID, SURF, ACCENT, GREY
    saved = (INK, INK2, GRID, SURF, ACCENT, GREY)
    if css_vars:
        INK, INK2, GRID, SURF, ACCENT, GREY = "var(--ink)", "var(--ink-2)", "var(--rule)", "var(--bg)", "var(--accent)", "var(--mark)"
    try:
        return _figure(summary, metric, t, title=not css_vars)
    finally:
        INK, INK2, GRID, SURF, ACCENT, GREY = saved


def _figure(summary, metric, t, title=True):
    PW, AX, PH, LEFT, GAPX, GAPY, TOP = 250, 186, 104, 96, 26, 64, 112
    lo, hi = -90, 130                                     # percent axis, clipped; clipped intervals get an arrow
    cols = [(s, m) for s in ("short", "long") for m in ("ticket", "free")]
    models = [m for m in ("A", "B") if m in summary]
    W = LEFT + len(cols) * (PW + GAPX) - GAPX + 4
    H = TOP + len(models) * (PH + GAPY) - GAPY + 26
    x = lambda v, x0: x0 + (max(lo, min(hi, v)) - lo) / (hi - lo) * AX
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}" role="img" aria-label="{esc(t[metric])}">',
         f'<rect width="{W}" height="{H}" fill="{SURF}"/>']
    if title:
        o += [f'<text x="0" y="24" font-size="19" font-weight="700" letter-spacing="-0.3" fill="{INK}">{esc(t[metric])}</text>',
              f'<text x="0" y="44" font-size="11.5" fill="{INK2}">{esc(t["sub"])}</text>']
    for ci, (suite, mode) in enumerate(cols):
        x0 = LEFT + ci * (PW + GAPX)
        o.append(f'<text x="{x0}" y="70" font-size="11.5" fill="{INK}"><tspan font-weight="700">{esc(t[suite])}</tspan> · {esc(t[mode])}</text>')
    for mi, m in enumerate(models):
        y0 = TOP + mi * (PH + GAPY)
        o.append(f'<text x="0" y="{y0 - 20}" font-size="13" font-weight="700" fill="{INK}">{esc(t[m])}</text>')
        for vi, v in enumerate(VARIANTS):
            yy = y0 + 16 + vi * 24
            o.append(f'<text x="{LEFT - 10}" y="{yy + 4}" font-size="11.5" text-anchor="end" fill="{INK}" font-weight="{700 if v == "autocheck" else 400}">{esc(t["names"][v])}</text>')
        for ci, (suite, mode) in enumerate(cols):
            x0 = LEFT + ci * (PW + GAPX)
            cell = summary[m].get(f"{suite}/{mode}", {})
            for tick in (-50, 0, 50, 100):
                o.append(f'<line x1="{x(tick, x0):.1f}" y1="{y0}" x2="{x(tick, x0):.1f}" y2="{y0 + PH}" stroke="{INK2 if tick == 0 else GRID}" stroke-width="1"/>')
                o.append(f'<text x="{x(tick, x0):.1f}" y="{y0 + PH + 13}" font-size="10" text-anchor="middle" fill="{INK2}">{tick:+d} %</text>' if tick else
                         f'<text x="{x(tick, x0):.1f}" y="{y0 + PH + 13}" font-size="10" text-anchor="middle" fill="{INK2}">0</text>')
            n = (cell.get("base") or {}).get("n")
            if n:
                o.append(f'<text x="{x0}" y="{y0 - 5}" font-size="10" fill="{INK2}">{n} {esc(t["runs"])}</text>')
            for vi, v in enumerate(VARIANTS):
                yy = y0 + 16 + vi * 24
                r = (cell.get(v) or {}).get(f"{metric}_vs_base")
                if not r:
                    o.append(f'<text x="{x(0, x0) + 6:.1f}" y="{yy + 4}" font-size="10" fill="{INK2}">{esc(t["nodata"])}</text>')
                    continue
                p, a, b = r[0] * 100, r[1] * 100, r[2] * 100
                col = ACCENT if v == "autocheck" else GREY
                o.append(f'<g><title>{esc(t["names"][v])}: {p:+.0f} % ({a:+.0f} to {b:+.0f})</title>'
                         f'<line x1="{x(a, x0):.1f}" y1="{yy}" x2="{x(b, x0):.1f}" y2="{yy}" stroke="{col}" stroke-width="2" stroke-linecap="round"/>')
                if b > hi:                                # interval runs off the axis
                    o.append(f'<path d="M{x0 + AX - 5} {yy - 4} L{x0 + AX + 1} {yy} L{x0 + AX - 5} {yy + 4}" fill="none" stroke="{col}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
                o.append(f'<circle cx="{x(p, x0):.1f}" cy="{yy}" r="5" fill="{col}" stroke="{SURF}" stroke-width="2"/>')
                o.append(f'<text x="{x0 + PW}" y="{yy + 4}" font-size="11.5" text-anchor="end" fill="{INK}" font-weight="{700 if v == "autocheck" else 400}">{p:+.0f} %</text></g>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    a = sys.argv[1:]
    labels = T["en"]
    tag = ""
    if "--labels" in a:                                   # a JSON file with the same keys as T["en"], for another language
        f = a[a.index("--labels") + 1]
        labels, tag = json.load(open(f, encoding="utf-8")), "_" + os.path.splitext(os.path.basename(f))[0]
    css_vars = "--css-vars" in a
    out = a[a.index("--out") + 1] if "--out" in a else os.path.join(HERE, "..", "docs")
    summary = json.load(open(os.path.join(HERE, "results", "summary.json")))
    os.makedirs(out, exist_ok=True)
    for metric in ("turns", "wall"):
        p = os.path.join(out, f"fig_{metric}{tag}{'_vars' if css_vars else ''}.svg")
        open(p, "w", encoding="utf-8").write(figure(summary, metric, labels, css_vars))
        print(p)


if __name__ == "__main__":
    main()
