// pi-autocheck: the harness does the routine work around a coding task, so the model does not spend turns on it.
//   1. Context pack   – before the first request: file tree, relevant files and the current result of the check.
//   2. Check loop     – after every turn in which files changed, the harness runs the check and reports once.
//   3. Settle guard   – the agent may not finish while the check fails (bounded).
//   4. Length guard   – a reply cut by the output limit before any tool call is continued with a nudge (bounded).
// The check command comes from AUTOCHECK_CMD, a "Verification" block in the prompt, repository detection,
// or the model itself (`set_check`), in that order.
// AUTOCHECK_LOOP=0 is the pack-only mode: only 1. (without the check result) is active, plus AUTOCHECK_PROTECT.
import { Type } from "typebox";
import {
  buildPack, checkFromPrompt, detectCheck, fingerprint, isProtected, listFiles, loadConfig, runCheck, systemNote,
  type CheckResult, type Config,
} from "./core.ts";

type Source = "env" | "prompt" | "detected" | "model" | "";

export default function autocheck(pi: any, env: Record<string, string | undefined> = process.env) {
  const cfg: Config = loadConfig(env);
  let root = process.cwd();
  let check = cfg.loop ? cfg.check : "";
  let source: Source = check ? "env" : "";
  let files: string[] = [];
  let print = "";               // fingerprint at the last check (or at start)
  let last: CheckResult | null = null;
  let settleLoops = 0, lengthLoops = 0;
  let nudgedNoCheck = false, started = false, disabled = false, changedEver = false;
  // A check that passed before any change proves nothing when it passes again; only a regression is news.
  let baselineOk = false, saidStillPasses = false, failedSince = false;
  // A slow check (AUTOCHECK_SLOW_MS) is not re-run after every turn: `dirty` remembers that files changed since its last run.
  let slow = false, dirty = false;
  const secs = (ms: number) => `${Math.max(1, Math.round(ms / 1000))} s`;
  const slowNote = (r: CheckResult) => ` It took ${secs(r.ms)}, so the harness runs it again only when you are about to finish. For faster feedback run a narrower command yourself.`;

  const custom = (content: string) => ({ type: "custom_message", customType: "autocheck", display: true, content });
  const describe = (r: CheckResult) => r.timedOut
    ? `timed out after ${cfg.timeoutMs < 1000 ? `${cfg.timeoutMs} ms` : `${Math.round(cfg.timeoutMs / 1000)} s`}`
    : r.ok ? "PASSED" : `FAILED (exit code ${r.code})`;

  function refresh(): boolean {
    files = listFiles(root);
    const now = fingerprint(root, files);
    const changed = now !== print;
    print = now;
    return changed;
  }

  function run(): CheckResult | null {
    if (!check || disabled) return null;
    last = runCheck(check, root, cfg);
    if (last.timedOut) disabled = true;   // a check that hangs is not run again
    slow = cfg.slowMs > 0 && !last.timedOut && last.ms > cfg.slowMs;
    dirty = false;
    print = fingerprint(root, files = listFiles(root));   // the check itself may create files (caches, temp dirs)
    return last;
  }

  if (cfg.loop) pi.registerTool({
    name: "set_check",
    label: "Set check",
    description: "Declare the shell command that proves the task is done (exit code 0 = done), for example the project's test command. " +
      "The harness runs it immediately and then again after every turn in which files changed, and reports the result. " +
      "Use it ONLY when the harness told you that no check is known, or that a check it detected itself passes before any change. " +
      "If the harness already reports check results, do not call this tool. Never run the check yourself afterwards.",
    promptSnippet: "Declare the command that proves the task is done; the harness then runs it for you",
    parameters: Type.Object({ command: Type.String({ description: "Shell command. Exit code 0 means the task is done." }) }),
    async execute(_id: string, params: any, _signal: any, _update: any, ctx: any) {
      const cmd = String(params?.command || "").trim();
      if (!cmd) return { content: [{ type: "text", text: "autocheck: empty command, nothing changed." }], details: { ok: null } };
      // A check given by AUTOCHECK_CMD or by the task is not the model's to replace (unless it timed out and is switched off).
      if ((source === "env" || source === "prompt") && !disabled) {
        // Models call this tool as "run the check now". The check stays, but they get what they came for: its result.
        if (ctx?.cwd) root = ctx.cwd;
        if (refresh()) changedEver = true;
        const r = run()!;
        const text = `autocheck: the check is fixed by the task and cannot be replaced: ${check}\nIts result right now: ${describe(r)}.` + (r.ok
          ? " Do not run it yourself. If the task is complete, write the final answer."
          : r.timedOut ? " The harness will not run it again; verify your work yourself."
          : ` The harness re-runs it after your next edits; do not run it yourself.\n${r.tail}`);
        return { content: [{ type: "text", text }], details: { ok: null, checkOk: r.ok } };
      }
      if (ctx?.cwd) root = ctx.cwd;
      check = cmd; source = "model"; disabled = false; settleLoops = 0;
      const r = run()!;
      baselineOk = r.ok; saidStillPasses = false; failedSince = false;
      const text = r.ok
        ? "autocheck: check accepted and it already PASSES. If the task is complete, write the final answer."
        : slow ? `autocheck: check accepted. Right now it ${describe(r)}.${slowNote(r)}\n${r.tail}`
        : `autocheck: check accepted. Right now it ${describe(r)}. The harness re-runs it after your edits; do not run it yourself.\n${r.tail}`;
      return { content: [{ type: "text", text }], details: { ok: r.ok, command: cmd } };
    },
  });

  /** Start of an agent run: resolve the check, build the pack (first run only), take the baseline result. */
  function prepare(prompt: string): { sections: string[]; packMode: "all" | "partial" | "none" } {
    if (cfg.loop && !cfg.check && cfg.fromPrompt) {
      const fromPrompt = checkFromPrompt(prompt);
      if (fromPrompt) { check = fromPrompt; source = "prompt"; disabled = false; }
    }
    const first = !started;
    started = true;
    settleLoops = 0; lengthLoops = 0; nudgedNoCheck = false; changedEver = false;   // all of these describe one agent run
    baselineOk = false; saidStillPasses = false; failedSince = false; slow = false; dirty = false;
    files = listFiles(root);
    if (cfg.loop && !check && cfg.detect) { check = detectCheck(root, files); if (check) source = "detected"; }

    const sections: string[] = [];
    let packMode: "all" | "partial" | "none" = "none";
    if (first && cfg.pack) {
      const pack = buildPack(root, prompt, files, cfg);
      packMode = pack.mode;
      if (pack.text) sections.push(`## Context pack (attached by the harness: ${pack.mode === "all" ? "the whole repository" : `${pack.included.length} of ${pack.included.length + pack.skipped} non-empty files`})\n\n${pack.text}`);
    }
    if (check) {
      const r = run();
      if (r) {
        baselineOk = r.ok;
        const origin = source === "detected" ? "detected from the repository" : source === "prompt" ? "taken from the task" : source === "env" ? "configured" : "declared";
        sections.push(`## Check (${origin})\n\`\`\`\n${check}\n\`\`\`\nCurrent result: ${describe(r)}` + (r.ok
          ? "\nIt passes before any change, so it may not cover this task. Verify the task yourself" +
            (source === "detected" || source === "model" ? ", or declare a better check with `set_check`." : ".")
          : `\n\`\`\`\n${r.tail}\n\`\`\``) + (slow ? `\n${slowNote(r).trim()}` : ""));
      }
    } else {
      print = fingerprint(root, files);
    }
    return { sections, packMode };
  }

  // AUTOCHECK_ATTACH=prompt: the pack becomes part of the user's own message instead of a separate message after it.
  // Measured on a 35B model the two placements cost the same number of turns and output tokens; `message` is the default
  // because it leaves the user's prompt as they wrote it.
  let pending: { packMode: "all" | "partial" | "none" } | null = null;
  if (cfg.attach === "prompt") pi.on("input", async (event: any, ctx: any) => {
    if (event?.source === "extension" || event?.streamingBehavior) return undefined;   // only a prompt that starts a run
    const text = String(event?.text || "");
    if (!text.trim() || text.trimStart().startsWith("/")) return undefined;            // commands, skills and templates expand later
    if (ctx?.cwd) root = ctx.cwd;
    const p = prepare(text);
    pending = { packMode: p.packMode };
    if (!p.sections.length) return undefined;
    return { action: "transform", text: `${text.trimEnd()}\n\n${p.sections.join("\n\n")}`, ...(event?.images ? { images: event.images } : {}) };
  });

  pi.on("before_agent_start", async (event: any, ctx: any) => {
    if (ctx?.cwd) root = ctx.cwd;
    const attached = pending;            // set when the input handler already put everything into the prompt
    pending = null;
    const p = attached ? { sections: [] as string[], packMode: attached.packMode } : prepare(String(event?.prompt || ""));
    const result: any = {};
    if (p.sections.length) result.message = { customType: "autocheck", display: true, content: p.sections.join("\n\n") };
    if (cfg.systemNote) {
      const note = systemNote({ hasPack: p.packMode !== "none", packAll: p.packMode === "all", hasCheck: !!check && !disabled, loop: cfg.loop, slow });
      if (note) result.systemPrompt = String(event?.systemPrompt || "") + note;
    }
    return Object.keys(result).length ? result : undefined;
  });

  // A command of the model's own that never returns (an endless loop, a prompt waiting for input) would hold the run
  // forever: pi's bash tool has no default timeout. Give such calls one; a call that sets its own timeout keeps it.
  const bashTimeout = cfg.loop ? cfg.bashTimeoutS : 0;
  if (cfg.protect.length || bashTimeout > 0) {
    pi.on("tool_call", async (event: any, ctx: any) => {
      if (event?.toolName === "bash" && bashTimeout > 0 && event.input && typeof event.input === "object" && event.input.timeout === undefined) {
        event.input.timeout = bashTimeout;
        return undefined;
      }
      if (!cfg.protect.length) return undefined;
      if (event?.toolName !== "edit" && event?.toolName !== "write") return undefined;
      const path = String(event?.input?.path || event?.input?.file_path || "");
      if (!isProtected(path, ctx?.cwd || root, cfg.protect)) return undefined;
      return { block: true, reason: `autocheck: "${path}" is protected and must not be changed. Change the implementation instead.` };
    });
  }

  pi.on("turn_end", async (event: any) => {
    if (!cfg.loop) return undefined;
    const msg = event?.message;
    const entries = [...(event?.entries || [])];
    const hadToolCalls = Array.isArray(msg?.content) && msg.content.some((c: any) => c?.type === "toolCall");

    // Length guard: the reply was cut by the output limit before it produced any tool call.
    if (msg?.stopReason === "length" && !hadToolCalls && lengthLoops < cfg.lengthLoops) {
      lengthLoops += 1;
      entries.push(custom("autocheck: your last reply hit the output limit before any tool call, so nothing was changed. " +
        "Do not plan the whole change at once. Make the next edit now: one file per tool call, several calls per turn."));
      return { entries, continue: true };
    }

    if (!refresh()) return undefined;
    changedEver = true;
    if (slow && check && !disabled) { dirty = true; return undefined; }   // a slow check waits for the settle guard
    const r = run();
    if (!r) return undefined;
    if (r.ok && baselineOk) {
      const again = failedSince;
      if (!again && saidStillPasses) return undefined;
      failedSince = false; saidStillPasses = true;
      entries.push(custom(`autocheck: files changed in this turn and the check ${again ? "passes again" : "still passes"}. ` +
        "It also passed before your changes, so it does not prove the task. Verify the task yourself before finishing."));
    } else if (r.ok) {
      entries.push(custom("autocheck: files changed in this turn and the check PASSED. Do not run it again. If the task is complete, write the final answer now."));
    } else if (r.timedOut) {
      entries.push(custom(`autocheck: the check ${describe(r)}; the harness will not run it again. Verify your work yourself.`));
    } else {
      failedSince = true;
      entries.push(custom(`autocheck: files changed in this turn and the check ${describe(r)}. The harness re-runs it after your next edits; do not run it yourself.\n${r.tail}`));
    }
    return { entries };
  });

  pi.on("agent_before_settle", async (event: any) => {
    if (!cfg.loop) return undefined;
    if (event?.outcome && event.outcome !== "completed") return undefined;
    const entries = [...(event?.entries || [])];
    const changedNow = refresh();
    if (changedNow) changedEver = true;
    if (!check) {
      if (!changedEver || nudgedNoCheck) return undefined;
      nudgedNoCheck = true;
      entries.push(custom("autocheck: you changed files but no check is known. Call `set_check` with the command that proves the task is done, or state in one sentence why there is none."));
      return { entries, continue: true };
    }
    if (disabled || settleLoops >= cfg.settleLoops) return undefined;
    const r = last && !changedNow && !dirty ? last : run();
    if (!r || r.ok || r.timedOut) return undefined;
    if (!changedEver && source !== "env" && source !== "prompt") return undefined;   // nothing was touched: a question, not a task
    settleLoops += 1;
    entries.push(custom(`autocheck: you are about to finish, but the check ${describe(r)}. Fix it before finishing (attempt ${settleLoops} of ${cfg.settleLoops}).\n${r.tail}`));
    return { entries, continue: true };
  });
}
