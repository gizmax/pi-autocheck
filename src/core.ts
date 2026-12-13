// pi-autocheck core: pure, synchronous helpers with no dependency on pi. Everything here is unit-tested.
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, lstatSync, openSync, readSync, closeSync, readFileSync, readdirSync, statSync } from "node:fs";
import { isAbsolute, join, normalize, relative, resolve, sep } from "node:path";

export const IGNORE_DIRS = new Set([
  ".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv", "env", "dist", "build", "target", "out",
  ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox", ".idea", ".vscode", ".next", ".nuxt", "coverage", ".cache",
]);

export interface Config {
  /** Explicit check command. Wins over everything else. */
  check: string;
  /** Read the check command from a fenced block under a "Verification"-style heading in the prompt. */
  fromPrompt: boolean;
  /** Detect the project's test command from the repository layout. */
  detect: boolean;
  /** Attach a context pack (files + baseline check result) before the first model request. */
  pack: boolean;
  /** Byte budget for file contents in the context pack. */
  packBytes: number;
  /** Largest single file that may enter the pack. */
  packFileBytes: number;
  /** How many times the harness may refuse to let the agent finish while the check fails. */
  settleLoops: number;
  /** How many times the harness may continue after a reply was cut by the output limit. */
  lengthLoops: number;
  /** Check timeout in milliseconds. */
  timeoutMs: number;
  /** A check that took longer than this is not re-run after every turn, only when the agent is about to finish. 0 = no limit. */
  slowMs: number;
  /** Lines / characters of check output shown to the model. */
  tailLines: number;
  tailChars: number;
  /** Path fragments the agent may not write to (edit/write tools), e.g. ["tests/"]. */
  protect: string[];
  /** Append the short "autocheck" section to the system prompt. */
  systemNote: boolean;
  /** Check loop, settle guard, length guard and `set_check`. Off = pack-only mode: the harness only attaches the context pack. */
  loop: boolean;
  /** Where the context pack and the check result go: sent as a separate message after the prompt, or appended to the prompt itself. */
  attach: "prompt" | "message";
  /** Timeout in seconds given to the model's `bash` calls that set none (0 = leave them alone). */
  bashTimeoutS: number;
}

const num = (v: string | undefined, d: number) => (v !== undefined && v !== "" && Number.isFinite(Number(v)) ? Number(v) : d);
const flag = (v: string | undefined, d: boolean) => (v === undefined || v.trim() === "" ? d : !/^(0|false|off|no)$/i.test(v.trim()));

export function loadConfig(env: Record<string, string | undefined> = process.env): Config {
  return {
    check: (env.AUTOCHECK_CMD || "").trim(),
    fromPrompt: flag(env.AUTOCHECK_FROM_PROMPT, true),
    detect: flag(env.AUTOCHECK_DETECT, true),
    pack: flag(env.AUTOCHECK_PACK, true),
    packBytes: num(env.AUTOCHECK_PACK_BYTES, 60000),
    packFileBytes: num(env.AUTOCHECK_PACK_FILE_BYTES, 16000),
    settleLoops: num(env.AUTOCHECK_SETTLE_LOOPS, 2),
    lengthLoops: num(env.AUTOCHECK_LENGTH_LOOPS, 2),
    timeoutMs: num(env.AUTOCHECK_TIMEOUT_MS, 120000),
    slowMs: Math.max(0, num(env.AUTOCHECK_SLOW_MS, 30000)),
    tailLines: num(env.AUTOCHECK_TAIL_LINES, 25),
    tailChars: num(env.AUTOCHECK_TAIL_CHARS, 2500),
    protect: (env.AUTOCHECK_PROTECT || "").split(",").map((s) => s.trim()).filter(Boolean),
    systemNote: flag(env.AUTOCHECK_SYSTEM_NOTE, true),
    loop: flag(env.AUTOCHECK_LOOP, true),
    attach: /^prompt$/i.test((env.AUTOCHECK_ATTACH || "").trim()) ? "prompt" : "message",
    bashTimeoutS: Math.max(0, num(env.AUTOCHECK_BASH_TIMEOUT, 300)),
  };
}

/** Repository files as sorted POSIX-style relative paths. Uses git when available, otherwise walks the tree. */
export function listFiles(root: string, max = 5000): string[] {
  if (existsSync(join(root, ".git"))) {
    // -z: NUL-separated, unquoted paths (without it git C-quotes non-ASCII names and they would be dropped below)
    const r = spawnSync("git", ["ls-files", "-co", "--exclude-standard", "-z"], { cwd: root, encoding: "utf8", timeout: 10000 });
    if (r.status === 0 && r.stdout.trim()) {
      return r.stdout.split("\0").filter((f) => f && !f.split("/").slice(0, -1).some((p) => IGNORE_DIRS.has(p)) && existsSync(join(root, f)))
        .sort().slice(0, max);
    }
  }
  const out: string[] = [];
  const walk = (dir: string) => {
    if (out.length >= max) return;
    let names: string[];
    try { names = readdirSync(dir).sort(); } catch { return; }
    for (const name of names) {
      if (out.length >= max) return;
      const full = join(dir, name);
      let st;
      try {
        st = lstatSync(full);
        // a symlink to a file is listed; a symlink to a directory is not followed (loops, trees outside the repository)
        if (st.isSymbolicLink()) { st = statSync(full); if (st.isDirectory()) continue; }
      } catch { continue; }
      if (st.isDirectory()) { if (!IGNORE_DIRS.has(name)) walk(full); }
      else if (st.isFile()) out.push(relative(root, full).split(sep).join("/"));
    }
  };
  walk(root);
  return out.sort();
}

/** True when the first 8 KiB contain no NUL byte. */
export function isTextFile(path: string): boolean {
  let fd: number | undefined;
  try {
    fd = openSync(path, "r");
    const buf = Buffer.alloc(8192);
    const n = readSync(fd, buf, 0, 8192, 0);
    return !buf.subarray(0, n).includes(0);
  } catch { return false; } finally { if (fd !== undefined) closeSync(fd); }
}

/** Cheap change detector: hash of path, size and mtime of every listed file. */
export function fingerprint(root: string, files: string[]): string {
  const h = createHash("sha1");
  for (const f of files) {
    try { const st = statSync(join(root, f)); h.update(`${f}\0${st.size}\0${st.mtimeMs}\0${st.mode}\n`); } catch { h.update(`${f}\0gone\n`); }
  }
  return h.digest("hex");
}

/** Guess the project's test command from its layout. Empty string when nothing is recognisable. */
export function detectCheck(root: string, files: string[] = listFiles(root)): string {
  const has = (f: string) => existsSync(join(root, f));
  const text = (f: string) => { try { return readFileSync(join(root, f), "utf8"); } catch { return ""; } };
  if (has("pytest.ini") || has("conftest.py") || /\[tool\.pytest/.test(text("pyproject.toml")) || /\[tool:pytest\]/.test(text("setup.cfg"))) {
    return "python3 -m pytest -q";
  }
  // `unittest discover -s tests` finds test*.py directly in tests/ and in sub-directories that are packages, nothing else.
  const listed = new Set(files);
  const discoverable = (f: string) => {
    const dirs = f.split("/").slice(0, -1);
    return dirs.every((_, i) => i === 0 || listed.has(dirs.slice(0, i + 1).join("/") + "/__init__.py"));
  };
  for (const d of ["tests", "test"]) {
    if (files.some((f) => f.startsWith(d + "/") && /(^|\/)test[^/]*\.py$/.test(f) && discoverable(f))) return `python3 -m unittest discover -s ${d} -q`;
  }
  if (files.some((f) => /^test_[^/]*\.py$/.test(f))) return "python3 -m unittest discover -q";
  // unittest's default pattern is test*.py: without -p it would run nothing for *_test.py ("NO TESTS RAN", exit code 5)
  if (files.some((f) => /^[^/]*_test\.py$/.test(f))) return "python3 -m unittest discover -q -p '*_test.py'";
  const pkg = text("package.json");
  if (pkg) {
    try {
      const t = JSON.parse(pkg)?.scripts?.test;
      if (typeof t === "string" && t.trim() && !/no test specified/.test(t)) {
        return has("pnpm-lock.yaml") ? "pnpm test" : has("yarn.lock") ? "yarn test" : has("bun.lockb") || has("bun.lock") ? "bun run test" : "npm test --silent";
      }
    } catch { /* invalid package.json: ignore */ }
  }
  if (has("Cargo.toml")) return "cargo test -q";
  if (has("go.mod")) return "go test ./...";
  if (/^test:/m.test(text("Makefile"))) return "make test";
  return "";
}

const VERIFY_HEADING = /^\s{0,3}(?:#{1,6}\s*|\*\*)?\s*(ověření|overeni|verifikace|verification|verify|how to verify|acceptance(?: check| test)?|check command|definition of done)(?![\p{L}\p{N}_])[^\n]*$/gimu;
const SHELL_TAG = /^(bash|sh|shell|zsh|console)$/i;

/**
 * The check command a prompt carries: the first fenced code block that follows a "Verification"-style heading,
 * plus every later block of the same section that is explicitly tagged as shell.
 * (A later block without a tag is as likely to be sample output as a command, so it is left out.)
 */
export function checkFromPrompt(prompt: string): string {
  prompt = prompt.normalize("NFC");   // "Ověření" typed with combining accents must match too
  const blocks = [...prompt.matchAll(/```([^\n]*)\n([\s\S]*?)```/g)]
    .map((b) => ({ from: b.index, to: b.index + b[0].length, tag: b[1].trim().split(/\s+/)[0] || "", body: b[2] }));
  const inBlock = (i: number) => blocks.some((b) => i > b.from && i < b.to);
  // "# comment" lines inside a code block are not headings
  const headings = [...prompt.matchAll(/^\s{0,3}#{1,6}\s/gm)].map((h) => h.index).filter((i) => !inBlock(i));
  // Every candidate heading is tried: a prose line that merely starts with a keyword must not hide the real heading.
  for (const m of prompt.matchAll(VERIFY_HEADING)) {
    const end = m.index + m[0].length;
    if (blocks.some((b) => end > b.from && end <= b.to)) continue;   // e.g. a "# verify input" comment inside a code block
    if (!blocks.some((b) => b.from >= end)) return "";
    const sectionEnd = headings.find((i) => i >= end) ?? prompt.length;   // the section ends at the next heading
    const section = blocks.filter((b) => b.from >= end && b.from < sectionEnd);
    if (!section.length) continue;
    const chosen = [section[0], ...section.slice(1).filter((b) => SHELL_TAG.test(b.tag))];
    const lines = chosen.flatMap((b) => b.body.split("\n").map((l) => l.replace(/^\s*\$\s+/, "").trimEnd()).filter((l) => l.trim() && !/^\s*#/.test(l)));
    // several command lines: the first failing one must fail the check, not only the last one
    return (lines.length > 1 ? "set -e\n" : "") + lines.join("\n").trim();
  }
  return "";
}

const NOISE = /ResourceWarning|tracemalloc|^\s*-{20,}\s*$|^\s*={20,}\s*$|^\s*$/;

/** Keep the informative end of a check's output: drop separators and known noise, cap lines and characters. */
export function filterOutput(text: string, maxLines = 25, maxChars = 2500): string {
  const lines = text.replace(/\r/g, "").split("\n").filter((l) => !NOISE.test(l));
  let tail = (maxLines > 0 ? lines.slice(-maxLines) : []).join("\n");   // slice(-0) would keep everything
  if (tail.length > maxChars) tail = "…" + (maxChars > 0 ? tail.slice(-maxChars) : "");
  return tail;
}

export interface CheckResult { ok: boolean; code: number | null; timedOut: boolean; tail: string; ms: number }

// The command runs as a background job with job control on, i.e. in its own process group, so that a timeout can kill
// the whole tree. (Killing bash alone leaves `sleep` in `a; sleep 99`, pipelines and the workers of `npm test` running.)
// The command comes in through the environment, so no quoting is involved; the exit status is the job's status.
const GROUP_RUNNER = [
  "exec 3>&2 2>/dev/null",   // bash's own job notices ("[1]+ Done …") must not end up in the check output
  "set -m",
  "trap 'kill -TERM -- -$pid; for i in 1 2 3 4 5; do kill -0 -- -$pid || break; sleep 0.2; done; kill -KILL -- -$pid' TERM INT",
  '( eval "$AUTOCHECK_INNER" ) 2>&3 3>&- & pid=$!',
  "wait $pid",
].join("\n");

export function runCheck(cmd: string, cwd: string, cfg: Pick<Config, "timeoutMs" | "tailLines" | "tailChars">): CheckResult {
  const t0 = Date.now();
  const r = spawnSync("bash", ["-c", GROUP_RUNNER], { cwd, encoding: "utf8", timeout: cfg.timeoutMs, maxBuffer: 32 * 1024 * 1024,
    env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1", AUTOCHECK_INNER: cmd } });
  const timedOut = (r.error as NodeJS.ErrnoException | undefined)?.code === "ETIMEDOUT" || r.signal === "SIGTERM";
  const tail = filterOutput((r.stdout || "") + (r.stderr || ""), cfg.tailLines, cfg.tailChars);
  return { ok: r.status === 0 && !timedOut, code: r.status, timedOut, tail, ms: Date.now() - t0 };
}

/** Files the prompt names: absolute paths under root, relative paths, or a basename (also a bare word like `Makefile`) that is unique in the repo. */
export function mentionedFiles(prompt: string, root: string, files: string[]): string[] {
  const set = new Set(files);
  const byBase = new Map<string, string[]>();
  for (const f of files) { const b = f.split("/").pop()!; byBase.set(b, [...(byBase.get(b) || []), f]); }
  const found: string[] = [];
  const add = (f: string) => { if (set.has(f) && !found.includes(f)) found.push(f); };
  const absRoot = resolve(root);
  // three token shapes: a path or name with an extension | a path with a slash (`/abs/dir`, `bin/run`) | a bare word (`Makefile`)
  for (const raw of prompt.match(/[\w@~.+\-/\\]+\.[A-Za-z0-9_]{1,8}\b|[\w@~.+\-]*(?:[/\\][\w@.+\-]+)+|\w[\w+\-]*/g) || []) {
    const tok = raw.replace(/\\/g, "/").replace(/^\.\//, "");
    if (isAbsolute(tok)) {
      const rel = relative(absRoot, resolve(tok)).split(sep).join("/");
      if (!rel.startsWith("..")) add(rel);
      continue;
    }
    if (set.has(tok)) { add(tok); continue; }
    if (!tok.includes("/")) { const hit = byBase.get(tok); if (hit && hit.length === 1) add(hit[0]); }
  }
  return found;
}

export interface Pack { text: string; included: string[]; mode: "all" | "partial" | "none"; skipped: number }

const TEST_PATH = /(^|\/)(tests?|spec|__tests__)\/|(^|\/)test_[^/]*$|_test\.[^/]*$|\.test\.[^/]*$|\.spec\.[^/]*$/;

/**
 * Deterministic context pack: the file tree plus file contents within a byte budget.
 * Order: files named in the prompt, then tests, then the remaining sources (small files first).
 * When everything fits, the model is told it has the whole repository.
 */
export function buildPack(root: string, prompt: string, files: string[], cfg: Pick<Config, "packBytes" | "packFileBytes">): Pack {
  const sizes = new Map<string, number>();
  const empty = new Set<string>();   // empty files (e.g. __init__.py) carry no content and never count as missing
  const eligible = files.filter((f) => {
    try {
      const st = statSync(join(root, f));
      if (!st.isFile() || st.size > cfg.packFileBytes) return false;
      if (st.size === 0) { empty.add(f); return false; }
      if (!isTextFile(join(root, f))) return false;
      sizes.set(f, st.size); return true;
    } catch { return false; }
  });
  const named = mentionedFiles(prompt, root, eligible);
  const tests = eligible.filter((f) => !named.includes(f) && TEST_PATH.test(f));
  const rest = eligible.filter((f) => !named.includes(f) && !tests.includes(f))
    .sort((a, b) => (sizes.get(a)! - sizes.get(b)!) || a.localeCompare(b));
  const included: string[] = [];
  let used = 0;
  for (const f of [...named, ...tests, ...rest]) {
    const s = sizes.get(f)!;
    if (used + s > cfg.packBytes) continue;
    included.push(f); used += s;
  }
  if (!included.length) return { text: "", included, mode: "none", skipped: files.length };
  const all = included.length + empty.size === files.length;
  const tree = files.length <= 400 ? files.join("\n") : files.slice(0, 400).join("\n") + `\n… (${files.length - 400} more)`;
  const parts = [
    `### File tree (${files.length} files)\n\`\`\`\n${tree}\n\`\`\``,
    ...included.map((f) => {
      const body = readFileSync(join(root, f), "utf8");
      // one backtick longer than the longest run in the file (never shorter than ```), so the body cannot close it
      const fence = "`".repeat(Math.max(3, (body.match(/`+/g) || []).reduce((n, run) => Math.max(n, run.length), 0) + 1));
      return `### ${f}\n${fence}\n${body.endsWith("\n") ? body : body + "\n"}${fence}`;
    }),
  ];
  return { text: parts.join("\n\n"), included, mode: all ? "all" : "partial", skipped: files.length - included.length - empty.size };
}

/** True when `path` (as given to an edit/write tool) falls under one of the protected fragments. */
export function isProtected(path: string, root: string, protect: string[]): boolean {
  if (!protect.length || !path) return false;
  // normalised (`tests/../src/a.py` is src/a.py) and lower-cased (`Tests/a.py` is the same file on a case-insensitive filesystem)
  const rel = normalize(isAbsolute(path) ? relative(resolve(root), resolve(path)) : path).split(sep).join("/").replace(/^\.\//, "").toLowerCase();
  return protect.some((p) => {
    const frag = p.replace(/^\.\//, "").toLowerCase();
    return frag.endsWith("/") ? rel.startsWith(frag) || rel.includes("/" + frag) : rel === frag || rel.endsWith("/" + frag) || rel.startsWith(frag + "/");
  });
}

export function systemNote(opts: { hasPack: boolean; packAll: boolean; hasCheck: boolean; loop?: boolean; slow?: boolean }): string {
  const loop = opts.loop !== false;
  if (!loop && !opts.hasPack) return "";   // pack-only mode without a pack: nothing to say
  const lines = ["", "## Autocheck (the harness does the routine work for you)"];
  if (opts.hasPack) {
    lines.push(opts.packAll
      ? "- The harness attached the whole repository under \"Context pack\". Do not re-read those files and do not list directories."
      : "- The harness attached the most relevant files under \"Context pack\". Do not re-read files that are already there.");
  }
  if (!loop) {
    // pack-only mode: no check lines at all
  } else if (opts.hasCheck && opts.slow) {
    lines.push("- The check command is slow, so the harness runs it itself only when you are about to finish, and reports the result. Do not run the full command yourself; for faster feedback run a narrower one (a single test file).");
  } else if (opts.hasCheck) {
    lines.push("- The harness runs the check command itself after every turn in which files changed, and reports the result to you. Do not run that command yourself.");
    lines.push("- When the harness reports that the check PASSED and the task is complete, write the final answer immediately. No extra verification steps.");
  } else {
    lines.push("- No check command is known yet. Before or together with your first edit, call `set_check` once with the command that proves the task is done (usually the project's tests). The harness then runs it for you after every turn in which files changed.");
  }
  lines.push("- Send independent edits in ONE turn as several tool calls instead of one edit per turn.");
  return lines.join("\n") + "\n";
}
