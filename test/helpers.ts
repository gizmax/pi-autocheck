// Shared test helpers: temp repositories, a fake `pi`, small probes. Not a test file itself (no *.test.ts suffix).
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, realpathSync, rmSync, statSync, utimesSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";

const made: string[] = [];

/** Fresh temp directory (real path, so /var vs /private/var never differs), optionally pre-filled with files. */
export function tmpRepo(files: Record<string, string | Buffer> = {}): string {
  const dir = realpathSync(mkdtempSync(join(tmpdir(), "pi-autocheck-")));
  made.push(dir);
  for (const [rel, body] of Object.entries(files)) write(dir, rel, body);
  return dir;
}

/** Write `body` to `root/rel`, creating parent directories. */
export function write(root: string, rel: string, body: string | Buffer = ""): string {
  const full = join(root, rel);
  mkdirSync(dirname(full), { recursive: true });
  writeFileSync(full, body);
  return full;
}

/** Remove every directory created by tmpRepo(). Register with `after(cleanup)`. */
export function cleanup(): void {
  for (const d of made.splice(0)) rmSync(d, { recursive: true, force: true });
}

/** Move a file's mtime by `seconds` without touching its content or size. */
export function shiftMtime(file: string, seconds: number): void {
  const st = statSync(file);
  const t = new Date(st.mtimeMs + seconds * 1000);
  utimesSync(file, t, t);
}

export function hasCommand(cmd: string, args: string[] = ["--version"]): boolean {
  const r = spawnSync(cmd, args, { encoding: "utf8" });
  return !r.error && r.status === 0;
}

/** Run git in `cwd` with a neutral identity; throws when git fails. */
export function git(cwd: string, ...args: string[]): string {
  const r = spawnSync("git", ["-c", "user.name=t", "-c", "user.email=t@example.invalid", ...args], { cwd, encoding: "utf8" });
  if (r.status !== 0) throw new Error(`git ${args.join(" ")} failed: ${r.stderr}`);
  return r.stdout;
}

export type Handler = (event: any, ctx: any) => any;

export interface FakePi {
  tools: any[];
  handlers: Map<string, Handler[]>;
  registerTool(tool: any): void;
  on(event: string, handler: Handler): void;
  /** Invoke the single handler registered for `event`. */
  emit(event: string, payload?: any, ctx?: any): Promise<any>;
  tool(name: string): any;
}

/** Minimal stand-in for pi's extension API: records tools and handlers, lets a test fire events. */
export function fakePi(): FakePi {
  const tools: any[] = [];
  const handlers = new Map<string, Handler[]>();
  return {
    tools,
    handlers,
    registerTool(tool) { tools.push(tool); },
    on(event, handler) { handlers.set(event, [...(handlers.get(event) || []), handler]); },
    async emit(event, payload, ctx) {
      const hs = handlers.get(event) || [];
      if (hs.length !== 1) throw new Error(`expected exactly one "${event}" handler, found ${hs.length}`);
      return hs[0](payload, ctx);
    },
    tool(name) {
      const t = tools.find((x) => x?.name === name);
      if (!t) throw new Error(`tool "${name}" is not registered`);
      return t;
    },
  };
}
