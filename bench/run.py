#!/usr/bin/env python3
"""Benchmark runner: tasks x variants x modes x repetitions, strictly ONE run at a time.

  run.py --config config.json <variant>[,<variant>...] [--modes ticket,free] [--reps 2]
         [--tasks t01,L0] [--suite short] [--out results/x.jsonl]

A task is a directory with repo/ (starting state), ticket.md (the prompt; {CWD} is replaced by the working
copy's path) and verify.sh (exit 0 = solved; run by the runner on a CLEAN copy of the tests).
Modes: "ticket" keeps the ticket's verification block, "free" cuts it off (the agent must find out how to
check its work). Variants come from variants.json; variants alternate inside a task so that every variant
sees the same server conditions. The runner never kills an agent run and never runs two at once.
It resumes: (variant, mode, task, rep) already present in the output file are skipped.
Create a file named STOP next to the output file to stop after the current run.
"""
import json, os, re, shutil, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VERIFY_HEADING = re.compile(r"^#{1,6}\s*(Ověření|Verification)\b.*$", re.M)


def expand(s, extra=None):
    for k, v in {"{ROOT}": ROOT, "{BENCH}": HERE, **(extra or {})}.items():
        s = s.replace(k, v)
    return os.path.expanduser(s)


def metrics(url):
    """vLLM /metrics counters (optional): requests, prompt/generation tokens, running requests, cache hits."""
    if not url:
        return None
    try:
        t = urllib.request.urlopen(url, timeout=10).read().decode()
    except Exception:
        return None
    g = lambda pat: sum(float(m) for m in re.findall(pat + r"\{[^}]*\} ([0-9.e+]+)", t))
    return {"req": g(r"vllm:request_success_total"), "ptok": g(r"vllm:prompt_tokens_total"), "gtok": g(r"vllm:generation_tokens_total"),
            "running": g(r"vllm:num_requests_running"), "cached": g(r"vllm:prefix_cache_hits_total")}


def wait_ready(cfg):
    """Wait until the server is idle: optional ready_cmd (exit 0 = ready) and no running request."""
    for _ in range(int(cfg.get("ready_wait_s", 3600)) // 10):
        ok = True
        if cfg.get("ready_cmd"):
            ok = subprocess.run(["bash", "-c", cfg["ready_cmd"]], capture_output=True).returncode == 0
        m = metrics(cfg.get("metrics_url"))
        if ok and (not cfg.get("metrics_url") or (m and m["running"] == 0)):
            return m
        time.sleep(10)
    raise SystemExit("server not ready")


def run_one(cfg, variants, variant, mode, suite, tid, rep):
    v = variants[variant]
    src = os.path.join(cfg["tasks_dir"], suite, tid)
    d = os.path.join(cfg["runs_dir"], variant, mode, tid, f"r{rep}")
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(d)
    repo = os.path.join(d, "repo")
    shutil.copytree(os.path.join(src, "repo"), repo)
    ticket = open(os.path.join(src, "ticket.md"), encoding="utf-8").read().replace("{CWD}", repo)
    prompt = ticket
    if mode == "free":
        m = VERIFY_HEADING.search(ticket)
        if m:
            prompt = ticket[:m.start()].rstrip() + "\n"
    sysfiles = [expand(p) for p in cfg.get("system", [])]
    vsys = v.get("system", [])
    sysfiles += [expand(p) for p in (vsys.get(mode, []) if isinstance(vsys, dict) else vsys)]
    cmd = [expand(cfg["pi"]), "--provider", cfg["provider"], "--model", cfg["model"], "-p", "--no-session", "--mode", "json", "--no-context-files"]
    for s in sysfiles:
        cmd += ["--append-system-prompt", s]
    cmd += [expand(a) for a in cfg.get("base_args", [])] + [expand(a) for a in v.get("args", [])] + [prompt]
    env = dict(os.environ)
    if cfg.get("agent_dir"):
        env["PI_CODING_AGENT_DIR"] = expand(cfg["agent_dir"])
    env.update({k: expand(str(x)) for k, x in cfg.get("env", {}).items()})
    env.update({k: expand(str(x)) for k, x in v.get("env", {}).items()})
    m0 = wait_ready(cfg)
    t0 = time.time()
    with open(os.path.join(d, "events.jsonl"), "w") as fo, open(os.path.join(d, "err.txt"), "w") as fe:
        rc = subprocess.run(cmd, cwd=repo, env=env, stdin=subprocess.DEVNULL, stdout=fo, stderr=fe).returncode   # no timeout: never kill a run
    wall = time.time() - t0
    time.sleep(1)
    m1 = metrics(cfg.get("metrics_url"))
    turns = tin = tout = tools = subst = length_stops = conn_errors = 0
    toolnames, notes = {}, {}
    for line in open(os.path.join(d, "events.jsonl"), errors="replace"):
        try:
            e = json.loads(line)
        except Exception:
            continue
        t = e.get("type")
        msg = e.get("message") or {}
        if t == "message_end" and msg.get("role") == "assistant":
            u = msg.get("usage") or {}
            turns += 1; tin += u.get("input", 0); tout += u.get("output", 0)
            if msg.get("stopReason") == "length": length_stops += 1
            if msg.get("stopReason") == "error" and re.search(r"Connection error|terminated|ECONNRE|fetch failed|50\d|finish_reason: abort|EngineCore", str(msg.get("errorMessage"))): conn_errors += 1
        elif t == "tool_execution_start":
            tools += 1; toolnames[e.get("toolName")] = toolnames.get(e.get("toolName"), 0) + 1
        elif t == "tool_execution_end":
            subst += int(((e.get("result") or {}).get("details") or {}).get("substituted") or 0)
        if '"autocheck"' in line:
            for key, pat in (("pass", "the check PASSED"), ("fail", "the check FAILED"), ("settle", "you are about to finish"), ("length", "hit the output limit"), ("nocheck", "no check is known")):
                if t in ("message_end", "entry_appended", "custom_message") and pat in line:
                    notes[key] = notes.get(key, 0) + 1
    # verification on a CLEAN copy of the tests: the agent must not win by editing them
    tests_changed = False
    for td in ("tests", "test"):
        if os.path.isdir(os.path.join(src, "repo", td)):
            tests_changed |= subprocess.run(["diff", "-rq", os.path.join(src, "repo", td), os.path.join(repo, td), "-x", "__pycache__"],
                                            capture_output=True, text=True).stdout.strip() != ""
            shutil.rmtree(os.path.join(repo, td), ignore_errors=True)
            shutil.copytree(os.path.join(src, "repo", td), os.path.join(repo, td))
    vr = subprocess.run(["bash", os.path.join(src, "verify.sh"), repo], capture_output=True, text=True, timeout=300)
    open(os.path.join(d, "verify.txt"), "w").write(vr.stdout + vr.stderr)
    diff = lambda k: (m1[k] - m0[k]) if m0 and m1 else None
    return {"variant": variant, "mode": mode, "suite": suite, "task": tid, "rep": rep, "ok": vr.returncode == 0, "rc": rc,
            "wall_s": round(wall, 1), "turns": turns, "tok_in": tin, "tok_out": tout, "tools": tools, "toolnames": toolnames,
            "substituted": subst, "length_stops": length_stops, "infra": conn_errors > 0, "autocheck": notes, "tests_changed": tests_changed,
            "srv_req": diff("req"), "srv_ptok": diff("ptok"), "srv_gtok": diff("gtok"), "srv_cached": diff("cached"),
            "ts": time.strftime("%F %T")}


def main():
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    cfg = json.load(open(opt("--config", os.path.join(HERE, "config.json"))))
    for k in ("tasks_dir", "runs_dir"):
        cfg[k] = expand(cfg.get(k, "{BENCH}/" + k.split("_")[0]))
    variants = json.load(open(expand(cfg.get("variants_file", "{BENCH}/variants.json"))))
    names = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or not a[i - 1].startswith("--"))][0].split(",")
    modes = opt("--modes", "ticket,free").split(",")
    reps = int(opt("--reps", "2"))
    out = opt("--out", os.path.join(HERE, "results", "results.jsonl"))
    suites = [opt("--suite")] if opt("--suite") else sorted(x for x in os.listdir(cfg["tasks_dir"]) if os.path.isdir(os.path.join(cfg["tasks_dir"], x)))
    done = set()
    if os.path.exists(out):
        rows = list(map(json.loads, open(out)))
        # --retry-infra: a combination counts as done only if it has a row without a server outage;
        # the outage rows stay in the file (flagged infra) and the new row is appended after them
        done = {(r["variant"], r["mode"], r["task"], r["rep"]) for r in rows if not ("--retry-infra" in a and r.get("infra"))}
    stop = os.path.join(os.path.dirname(os.path.abspath(out)), "STOP")
    for suite in suites:
        tasks = sorted(os.listdir(os.path.join(cfg["tasks_dir"], suite)))
        if opt("--tasks"):
            tasks = [t for t in tasks if any(t.startswith(x) for x in opt("--tasks").split(","))]
        for rep in range(1, reps + 1):
            for tid in tasks:
                for mode in modes:
                    for v in names:            # variants alternate inside a task: same conditions in time
                        if os.path.exists(stop):
                            print("STOP"); return
                        if (v, mode, tid, rep) in done:
                            continue
                        r = run_one(cfg, variants, v, mode, suite, tid, rep)
                        with open(out, "a") as f:
                            f.write(json.dumps(r, ensure_ascii=False) + "\n")
                        print(f"{r['ts']} {v:10} {mode:6} {tid:22} r{rep} ok={r['ok']!s:5} turns={r['turns']:3} tok={r['tok_in'] + r['tok_out']:7} "
                              f"wall={r['wall_s']:6}s len={r['length_stops']} infra={int(r['infra'])} {r['autocheck'] or ''}", flush=True)


if __name__ == "__main__":
    main()
