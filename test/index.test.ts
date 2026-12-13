// index.ts: the extension driven through a fake `pi`, real temp directories and real tiny shell checks.
import assert from "node:assert/strict";
import { existsSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, describe, test } from "node:test";
import autocheck from "../src/index.ts";
import { cleanup, fakePi, hasCommand, shiftMtime, tmpRepo, write } from "./helpers.ts";

after(cleanup);

const HAS_MAKE = hasCommand("make");
const FENCE = "```";
/** Fails with exit code 1 and no output until done.txt exists. */
const FAILING = "test -f done.txt";
/** Fails with exit code 3 and a message until done.txt exists. */
const VERBOSE = 'test -f done.txt || { echo "done.txt is missing"; exit 3; }';
const MAKEFILE = "test:\n\t@test -f done.txt\n";
const RUNS_NOTE = "runs the check command itself";
const NO_CHECK_NOTE = "No check command is known yet";

/** A task prompt with the check in a fenced block under the Czech "Ověření" heading. */
const task = (cmd: string) => `Implement the feature in app.txt.\n\n## Ověření\n\n${FENCE}bash\n${cmd}\n${FENCE}\n`;
const assistant = (content: any = [{ type: "text", text: "Done." }], stopReason = "stop") => ({ role: "assistant", content, stopReason });
const CUT = { message: assistant([{ type: "text", text: "First I will plan the whole" }], "length") };

function session(files: Record<string, string> = {}, env: Record<string, string> = {}) {
  const dir = tmpRepo(files);
  const pi = fakePi();
  autocheck(pi, env);
  const ctx = { cwd: dir };
  return {
    dir, pi, ctx,
    start: (prompt: string, systemPrompt = "BASE") => pi.emit("before_agent_start", { prompt, systemPrompt }, ctx),
    turnEnd: (event: any = {}) => pi.emit("turn_end", { message: assistant(), ...event }, ctx),
    settle: (event: any = { outcome: "completed" }) => pi.emit("agent_before_settle", event, ctx),
    setCheck: (command: unknown) => pi.tool("set_check").execute("call-1", { command }, undefined, undefined, ctx),
    toolCall: (toolName: string, input: any) => pi.emit("tool_call", { toolName, input }, ctx),
  };
}

/** The single entry a handler appended, with its envelope verified. */
function onlyEntry(result: any): string {
  assert.ok(result, "handler returned nothing");
  assert.equal(result.entries.length, 1, "exactly one entry");
  const e = result.entries[0];
  assert.deepEqual({ type: e.type, customType: e.customType, display: e.display }, { type: "custom_message", customType: "autocheck", display: true });
  assert.equal(typeof e.content, "string");
  return e.content;
}
const lines = (file: string) => (existsSync(file) ? readFileSync(file, "utf8").split("\n").filter(Boolean).length : 0);

describe("registration", () => {
  test("registers set_check, three lifecycle handlers and the tool_call handler (bash timeout); no input handler by default", () => {
    const pi = fakePi();
    autocheck(pi, {});
    assert.deepEqual(pi.tools.map((t) => t.name), ["set_check"]);
    assert.deepEqual([...pi.handlers.keys()].sort(), ["agent_before_settle", "before_agent_start", "tool_call", "turn_end"]);
    for (const [name, hs] of pi.handlers) assert.equal(hs.length, 1, `one handler for ${name}`);
  });

  test("set_check is a well-formed tool definition", () => {
    const pi = fakePi();
    autocheck(pi, {});
    const tool = pi.tool("set_check");
    assert.equal(typeof tool.label, "string");
    assert.ok(tool.description.length > 20);
    assert.equal(typeof tool.execute, "function");
    assert.equal(tool.parameters.type, "object");
    assert.equal(tool.parameters.properties.command.type, "string");
    assert.deepEqual(tool.parameters.required, ["command"]);
  });

  test("AUTOCHECK_PROTECT adds the tool_call handler", () => {
    const pi = fakePi();
    autocheck(pi, { AUTOCHECK_PROTECT: "tests/" });
    assert.equal(pi.handlers.get("tool_call")?.length, 1);
    const blank = fakePi();
    autocheck(blank, { AUTOCHECK_PROTECT: " , ", AUTOCHECK_BASH_TIMEOUT: "0" });
    assert.equal(blank.handlers.has("tool_call"), false, "a blank list protects nothing");
  });

  test("without an env argument the extension reads process.env", () => {
    const before = process.env.AUTOCHECK_PROTECT;
    process.env.AUTOCHECK_PROTECT = "tests/";
    try {
      const pi = fakePi();
      autocheck(pi);
      assert.equal(pi.handlers.has("tool_call"), true);
    } finally {
      if (before === undefined) delete process.env.AUTOCHECK_PROTECT; else process.env.AUTOCHECK_PROTECT = before;
    }
  });
});

describe("pack-only mode (AUTOCHECK_LOOP=0)", () => {
  const OFF = { AUTOCHECK_LOOP: "0" };
  const WHOLE = "attached the whole repository";
  const ONE_TURN = "Send independent edits in ONE turn";

  test("set_check is not registered; protect still is when configured", () => {
    const pi = fakePi();
    autocheck(pi, OFF);
    assert.deepEqual(pi.tools, []);
    assert.equal(pi.handlers.has("before_agent_start"), true);
    assert.equal(pi.handlers.has("tool_call"), false);
    const prot = fakePi();
    autocheck(prot, { ...OFF, AUTOCHECK_PROTECT: "tests/" });
    assert.deepEqual(prot.tools, []);
    assert.equal(prot.handlers.get("tool_call")?.length, 1);
    for (const v of ["false", "off", "no", " 0 "]) {
      const p = fakePi();
      autocheck(p, { AUTOCHECK_LOOP: v });
      assert.deepEqual(p.tools, [], `AUTOCHECK_LOOP=${JSON.stringify(v)}`);
    }
    const on = fakePi();
    autocheck(on, { AUTOCHECK_LOOP: "1" });
    assert.deepEqual(on.tools.map((t) => t.name), ["set_check"]);
  });

  test("the start attaches the pack and a pack-only note: no Check section, no check lines", async () => {
    const s = session({ "app.txt": "hello\n", "Makefile": MAKEFILE }, OFF);
    const r = await s.start(task(VERBOSE));
    assert.deepEqual(Object.keys(r).sort(), ["message", "systemPrompt"]);
    const c: string = r.message.content;
    assert.ok(c.startsWith("## Context pack (attached by the harness: the whole repository)\n\n### File tree (2 files)\n"), c);
    assert.ok(c.includes(`### app.txt\n${FENCE}\nhello\n${FENCE}`));
    assert.ok(!c.includes("## Check") && !c.includes("Current result"), c);
    assert.ok(r.systemPrompt.startsWith("BASE\n## Autocheck"));
    assert.ok(r.systemPrompt.includes(WHOLE) && r.systemPrompt.includes(ONE_TURN));
    assert.ok(!r.systemPrompt.includes(RUNS_NOTE) && !r.systemPrompt.includes(NO_CHECK_NOTE) && !r.systemPrompt.includes("set_check") && !r.systemPrompt.includes("PASSED"));
    assert.equal(r.systemPrompt.split("\n").filter((l: string) => l.startsWith("- ")).length, 2, "pack line + one-turn line");
  });

  test("no check is resolved or run: not AUTOCHECK_CMD, not the prompt block, not a detected one", async () => {
    const counter = join(tmpRepo(), "runs.log");
    const count = `echo run >> '${counter}'`;
    const s = session({ "app.txt": "hello\n", "Makefile": `test:\n\t@${count}\n` }, { ...OFF, AUTOCHECK_CMD: `${count}; false` });
    const r = await s.start(task(`${count}; false`));
    assert.ok(!r.message.content.includes("## Check"));
    write(s.dir, "new.txt", "n");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal(await s.settle(), undefined);
    await s.start(task(`${count}; false`));
    write(s.dir, "more.txt", "n");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal(await s.settle(), undefined);
    assert.equal(lines(counter), 0, "nothing was ever executed");
  });

  test("turn_end does nothing: no check report, no length guard", async () => {
    const s = session({ "app.txt": "hello\n" }, OFF);
    await s.start(task(FAILING));
    assert.equal(await s.turnEnd(), undefined);
    write(s.dir, "new.txt", "n");
    assert.equal(await s.turnEnd({ entries: [{ type: "message", id: "a" }] }), undefined);
    assert.equal(await s.turnEnd(CUT), undefined, "a cut reply is not continued");
    assert.equal(await s.turnEnd(CUT), undefined);
  });

  test("agent_before_settle does nothing: no settle guard, no set_check nudge", async () => {
    const s = session({ "app.txt": "hello\n" }, OFF);
    await s.start(task(FAILING));
    assert.equal(await s.settle(), undefined, "a failing task check does not hold the agent back");
    write(s.dir, "new.txt", "n");
    assert.equal(await s.settle(), undefined);
    const n = session({ "app.txt": "hello\n" }, OFF);
    await n.start("Do it.");
    write(n.dir, "new.txt", "n");
    assert.equal(await n.settle({ outcome: "completed", entries: [{ type: "message" }] }), undefined, "no nudge about a missing check");
  });

  test("a partial pack gets the partial note", async () => {
    const s = session({ "a.txt": "tiny\n", "b.txt": "x".repeat(200) + "\n" }, { ...OFF, AUTOCHECK_PACK_BYTES: "50" });
    const r = await s.start("Do it.");
    assert.ok(r.message.content.startsWith("## Context pack (attached by the harness: 1 of 2 non-empty files)"));
    assert.ok(r.systemPrompt.includes("attached the most relevant files") && r.systemPrompt.includes(ONE_TURN));
    assert.ok(!r.systemPrompt.includes("set_check"));
  });

  test("without a pack there is no system note at all: nothing is returned", async () => {
    assert.equal(await session({ "app.txt": "hello\n" }, { ...OFF, AUTOCHECK_PACK: "0" }).start(task(FAILING)), undefined, "pack switched off");
    assert.equal(await session({}, OFF).start("Create app.txt."), undefined, "empty repository");
    assert.equal(await session({ "blob.bin": "\u0000\u0001" }, OFF).start("Do it."), undefined, "nothing eligible for the pack");
  });

  test("later starts attach nothing (the pack is sent once, and there is nothing else)", async () => {
    const s = session({ "app.txt": "hello\n" }, OFF);
    assert.ok((await s.start("Do it.")).message.content.includes("## Context pack"));
    assert.equal(await s.start(task(FAILING)), undefined);
    assert.equal(await s.start("And more."), undefined);
  });

  test("AUTOCHECK_SYSTEM_NOTE=0 leaves only the pack message", async () => {
    const s = session({ "app.txt": "hello\n" }, { ...OFF, AUTOCHECK_SYSTEM_NOTE: "0" });
    const r = await s.start("Do it.");
    assert.deepEqual(Object.keys(r), ["message"]);
    assert.ok(r.message.content.startsWith("## Context pack"));
  });

  test("protect keeps working", async () => {
    const s = session({ "tests/test_a.py": "x", "src/a.py": "x" }, { ...OFF, AUTOCHECK_PROTECT: "tests/" });
    await s.start("Do it.");
    const r = await s.toolCall("write", { path: "tests/test_a.py", content: "y" });
    assert.equal(r.block, true);
    assert.match(r.reason, /"tests\/test_a\.py" is protected/);
    assert.equal(await s.toolCall("edit", { path: "src/a.py" }), undefined);
  });

  test("the default (loop on) is unchanged by the new switch", async () => {
    const s = session({ "app.txt": "hello\n" }, { AUTOCHECK_LOOP: "1" });
    const r = await s.start(task(FAILING));
    assert.ok(r.message.content.includes("## Check (taken from the task)") && r.systemPrompt.includes(RUNS_NOTE));
    assert.equal((await s.settle()).continue, true);
  });
});

describe("before_agent_start: resolving the check", () => {
  test("(a) check from the prompt block: baseline FAIL, context pack and extended system prompt", async () => {
    const s = session({ "app.txt": "hello\n", "notes/todo.md": "- one\n" });
    const r = await s.start(task(VERBOSE));
    assert.deepEqual(Object.keys(r).sort(), ["message", "systemPrompt"]);
    assert.equal(r.message.customType, "autocheck");
    assert.equal(r.message.display, true);
    const c: string = r.message.content;
    assert.ok(c.startsWith("## Context pack (attached by the harness: the whole repository)\n\n### File tree (2 files)\n"), c);
    assert.ok(c.includes(`### app.txt\n${FENCE}\nhello\n${FENCE}`));
    assert.ok(c.includes(`### notes/todo.md\n${FENCE}\n- one\n${FENCE}`));
    assert.ok(c.endsWith(`## Check (taken from the task)\n${FENCE}\n${VERBOSE}\n${FENCE}\nCurrent result: FAILED (exit code 3)\n${FENCE}\ndone.txt is missing\n${FENCE}`), c);
    assert.ok(r.systemPrompt.startsWith("BASE\n## Autocheck"), "the original system prompt is kept in front");
    assert.ok(r.systemPrompt.includes("attached the whole repository"));
    assert.ok(r.systemPrompt.includes(RUNS_NOTE));
    assert.ok(!r.systemPrompt.includes(NO_CHECK_NOTE));
  });

  test("a multi-line prompt block runs with `set -e`: the first failing line fails the check", async () => {
    const s = session({ "app.txt": "hello\n" });
    const r = await s.start(task("test -f done.txt\necho reached-the-end"));
    const c: string = r.message.content;
    assert.ok(c.includes(`## Check (taken from the task)\n${FENCE}\nset -e\ntest -f done.txt\necho reached-the-end\n${FENCE}\nCurrent result: FAILED (exit code 1)`), c);
    assert.ok(!c.includes("reached-the-end\n" + FENCE + "\n" + FENCE), c);
    write(s.dir, "done.txt", "ok");
    assert.match(onlyEntry(await s.turnEnd()), /PASSED/);
  });

  test("a partial pack says how many files were attached", async () => {
    const s = session({ "a.txt": "tiny\n", "b.txt": "x".repeat(200) + "\n", "empty.txt": "" }, { AUTOCHECK_PACK_BYTES: "50" });
    const r = await s.start("Do it.");
    assert.ok(r.message.content.startsWith("## Context pack (attached by the harness: 1 of 2 non-empty files)\n\n### File tree (3 files)"), r.message.content);
    assert.ok(r.message.content.includes("### a.txt\n"));
    assert.ok(!r.message.content.includes("### b.txt\n"));
    assert.ok(r.systemPrompt.includes("attached the most relevant files"));
  });

  test("(b) check detected from the repository when the prompt has none", async () => {
    const s = session({ "Makefile": MAKEFILE, "app.txt": "hello\n" });
    const r = await s.start("Implement the feature in app.txt.");
    const c: string = r.message.content;
    assert.ok(c.includes(`## Check (detected from the repository)\n${FENCE}\nmake test\n${FENCE}\nCurrent result: `), c);
    assert.ok(r.systemPrompt.includes(RUNS_NOTE));
    if (HAS_MAKE) {
      assert.match(c, /Current result: FAILED \(exit code \d+\)/);
      write(s.dir, "done.txt", "ok\n");
      assert.match(onlyEntry(await s.turnEnd()), /the check PASSED/);
    }
  });

  test("a Verification heading without a block falls back to detection", async () => {
    const s = session({ "Makefile": MAKEFILE });
    const r = await s.start("Fix it.\n\n## Ověření\n\nVšechny testy projdou.\n");
    assert.ok(r.message.content.includes("## Check (detected from the repository)"));
  });

  test("(c) AUTOCHECK_CMD wins over the prompt block and over detection", async () => {
    const s = session({ "Makefile": MAKEFILE, "app.txt": "x\n" }, { AUTOCHECK_CMD: "test -f env.txt" });
    const r = await s.start(task("test -f prompt.txt"));
    const check: string = r.message.content.slice(r.message.content.indexOf("## Check"));
    assert.ok(check.startsWith(`## Check (configured)\n${FENCE}\ntest -f env.txt\n${FENCE}\nCurrent result: FAILED (exit code 1)`), check);
    assert.ok(!check.includes("prompt.txt") && !check.includes("make test"));
    write(s.dir, "prompt.txt", "x");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED/, "the prompt's check is not the one in use");
    write(s.dir, "env.txt", "x");
    assert.match(onlyEntry(await s.turnEnd()), /PASSED/);
  });

  test("the prompt block wins over detection", async () => {
    const s = session({ "Makefile": MAKEFILE });
    const r = await s.start(task(FAILING));
    assert.ok(r.message.content.includes("## Check (taken from the task)"));
    assert.ok(!r.message.content.includes("detected from the repository"));
  });

  test("AUTOCHECK_FROM_PROMPT=0 ignores the prompt block", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_FROM_PROMPT: "0" });
    const r = await s.start(task(FAILING));
    assert.ok(!r.message.content.includes("## Check"));
    assert.ok(r.systemPrompt.includes(NO_CHECK_NOTE));
  });

  test("AUTOCHECK_DETECT=0 switches repository detection off", async () => {
    const s = session({ "Makefile": MAKEFILE }, { AUTOCHECK_DETECT: "0" });
    const r = await s.start("Do it.");
    assert.ok(!r.message.content.includes("## Check"));
    assert.ok(r.systemPrompt.includes(NO_CHECK_NOTE));
  });

  test("a check that passes before any change is reported with a warning instead of output", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: "printf 'OUT%s\\n' PUT" });
    const r = await s.start("Do it.");
    const check: string = r.message.content.slice(r.message.content.indexOf("## Check"));
    assert.ok(check.includes("Current result: PASSED\nIt passes before any change"), check);
    assert.ok(!check.includes("`set_check`"), "a configured check is fixed, so set_check is not offered");
    assert.ok(!check.includes("OUTPUT"), "the output of a passing check is not shown");
  });

  test("a detected check that passes before any change offers set_check", async () => {
    const s = session({ "Makefile": "test:\n\t@true\n", "app.txt": "x\n" });
    const r = await s.start("Do it.");
    const check: string = r.message.content.slice(r.message.content.indexOf("## Check"));
    if (!check.includes("Current result: PASSED")) return;   // make is not available here
    assert.ok(check.includes("It passes before any change") && check.includes("`set_check`"), check);
  });

  test("no check anywhere: pack only, and the system prompt asks for set_check", async () => {
    const s = session({ "app.txt": "x\n" });
    const r = await s.start("Do it.");
    assert.ok(r.message.content.startsWith("## Context pack"));
    assert.ok(!r.message.content.includes("## Check"));
    assert.ok(r.systemPrompt.includes(NO_CHECK_NOTE) && r.systemPrompt.includes("`set_check`"));
  });

  test("an event without systemPrompt still gets the note", async () => {
    const s = session({ "app.txt": "x\n" });
    const r = await s.pi.emit("before_agent_start", { prompt: "Do it." }, s.ctx);
    assert.ok(r.systemPrompt.startsWith("\n## Autocheck"));
  });
});

describe("(k) switches", () => {
  test("AUTOCHECK_PACK=0: no context pack, check and note stay", async () => {
    const s = session({ "app.txt": "hello\n" }, { AUTOCHECK_PACK: "0", AUTOCHECK_CMD: FAILING });
    const r = await s.start("Do it.");
    assert.ok(r.message.content.startsWith("## Check (configured)"), r.message.content);
    assert.ok(!r.message.content.includes("Context pack") && !r.message.content.includes("### app.txt"));
    assert.ok(r.systemPrompt.includes("## Autocheck") && r.systemPrompt.includes(RUNS_NOTE));
    assert.ok(!r.systemPrompt.includes("Context pack"));
  });

  test("AUTOCHECK_SYSTEM_NOTE=0: the system prompt is left alone, the message stays", async () => {
    const s = session({ "app.txt": "hello\n" }, { AUTOCHECK_SYSTEM_NOTE: "0", AUTOCHECK_CMD: FAILING });
    const r = await s.start("Do it.");
    assert.deepEqual(Object.keys(r), ["message"]);
    assert.ok(r.message.content.includes("## Context pack") && r.message.content.includes("## Check (configured)"));
  });

  test("pack off, note on, no check: only the system prompt is returned", async () => {
    const s = session({ "app.txt": "hello\n" }, { AUTOCHECK_PACK: "0" });
    const r = await s.start("Do it.");
    assert.deepEqual(Object.keys(r), ["systemPrompt"]);
    assert.ok(r.systemPrompt.includes(NO_CHECK_NOTE));
  });

  test("both off and no check: nothing is returned", async () => {
    const s = session({ "app.txt": "hello\n" }, { AUTOCHECK_PACK: "0", AUTOCHECK_SYSTEM_NOTE: "0" });
    assert.equal(await s.start("Do it."), undefined);
  });

  test("an empty repository yields no pack and no pack line in the note", async () => {
    const s = session({});
    const r = await s.start("Create app.txt.");
    assert.equal(r.message, undefined);
    assert.ok(!r.systemPrompt.includes("Context pack"));
  });
});

describe("(d) turn_end: the check loop", () => {
  test("no file change → undefined", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal(await s.turnEnd({ entries: [{ type: "message", id: 1 }] }), undefined);
  });

  test("change + failing check → exactly one custom message mentioning FAILED, reported once", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: VERBOSE });
    await s.start("Do it.");
    write(s.dir, "new.txt", "n\n");
    const r = await s.turnEnd();
    assert.deepEqual(Object.keys(r), ["entries"], "a failing check alone does not force another turn");
    const text = onlyEntry(r);
    assert.ok(text.startsWith("autocheck: files changed in this turn and the check FAILED (exit code 3)."), text);
    assert.ok(text.endsWith("\ndone.txt is missing"), "the tail of the output is attached");
    assert.equal(await s.turnEnd(), undefined, "no second report without a further change");
  });

  test("change + passing check → PASSED", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: VERBOSE });
    await s.start("Do it.");
    write(s.dir, "done.txt", "ok\n");
    const r = await s.turnEnd();
    const text = onlyEntry(r);
    assert.ok(text.includes("the check PASSED"), text);
    assert.ok(!text.includes("FAILED"));
    assert.equal(r.continue, undefined);
    assert.equal(await s.turnEnd(), undefined);
  });

  test("fail → fix → pass across turns", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    write(s.dir, "step1.txt", "1");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED \(exit code 1\)/);
    write(s.dir, "done.txt", "ok");
    assert.match(onlyEntry(await s.turnEnd()), /PASSED/);
    rmSync(join(s.dir, "done.txt"));
    assert.match(onlyEntry(await s.turnEnd()), /FAILED \(exit code 1\)/, "a regression is reported too");
  });

  test("pre-existing event.entries are preserved, in front, and the input array is not mutated", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    const prior = [{ type: "message", id: "a" }, { type: "custom_message", customType: "other", content: "keep me" }];
    write(s.dir, "new.txt", "n\n");
    const r = await s.turnEnd({ entries: prior });
    assert.equal(r.entries.length, 3);
    assert.deepEqual(r.entries.slice(0, 2), [{ type: "message", id: "a" }, { type: "custom_message", customType: "other", content: "keep me" }]);
    assert.equal(r.entries[2].customType, "autocheck");
    assert.match(r.entries[2].content, /FAILED/);
    assert.equal(prior.length, 2);
  });

  test("every kind of change is noticed: edit, mtime-only touch, delete, new file in a new directory", async () => {
    const s = session({ "app.txt": "x\n", "old.txt": "o\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    writeFileSync(join(s.dir, "app.txt"), "x plus more\n");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED/, "edit");
    shiftMtime(join(s.dir, "app.txt"), 7);
    assert.match(onlyEntry(await s.turnEnd()), /FAILED/, "touch");
    rmSync(join(s.dir, "old.txt"));
    assert.match(onlyEntry(await s.turnEnd()), /FAILED/, "delete");
    write(s.dir, "pkg/sub/new.txt", "n");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED/, "new file");
    assert.equal(await s.turnEnd(), undefined);
  });

  test("changes inside ignored directories do not trigger the check", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    write(s.dir, "node_modules/pkg/index.js", "x");
    write(s.dir, "__pycache__/app.pyc", "x");
    assert.equal(await s.turnEnd(), undefined);
  });

  test("files written by the check itself do not count as a change", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: `date >> check.log; echo line >> check.log; ${FAILING}` });
    await s.start("Do it.");
    assert.ok(existsSync(join(s.dir, "check.log")), "the baseline run created the log");
    assert.equal(await s.turnEnd(), undefined);
    write(s.dir, "new.txt", "n");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED/);
    assert.equal(await s.turnEnd(), undefined, "the log grew during the check, yet nothing is reported twice");
  });

  test("without a check a change is not reported at turn_end", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    write(s.dir, "new.txt", "n");
    assert.equal(await s.turnEnd(), undefined);
  });
});

describe("a check that passed before any change proves nothing when it passes again", () => {
  test("the first pass after an edit says so once, later passes are silent", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: "printf ok" });
    await s.start("Change app.txt.");
    write(s.dir, "app.txt", "y\n");
    const text = onlyEntry(await s.turnEnd());
    assert.ok(text.includes("still passes") && text.includes("Verify the task yourself"), text);
    assert.ok(!text.includes("the check PASSED") && !text.includes("write the final answer"), text);
    write(s.dir, "app.txt", "z\n");
    assert.equal(await s.turnEnd(), undefined);
  });

  test("a regression is reported, and so is the recovery, without claiming the task is done", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: "test ! -f broken.txt" });
    await s.start("Change app.txt.");
    write(s.dir, "broken.txt", "b\n");
    assert.match(onlyEntry(await s.turnEnd()), /the check FAILED \(exit code 1\)/);
    rmSync(join(s.dir, "broken.txt"));
    const text = onlyEntry(await s.turnEnd());
    assert.ok(text.includes("passes again") && text.includes("Verify the task yourself"), text);
    assert.ok(!text.includes("write the final answer"), text);
  });

  test("a check that failed before any change keeps the plain PASSED message", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Create done.txt.");
    write(s.dir, "done.txt", "d\n");
    assert.match(onlyEntry(await s.turnEnd()), /the check PASSED/);
  });

  test("the state is per run: a new prompt with a failing baseline reports PASSED again", async () => {
    const s = session({ "app.txt": "x\n", "done.txt": "d\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("First task.");
    write(s.dir, "app.txt", "y\n");
    assert.ok(onlyEntry(await s.turnEnd()).includes("still passes"));
    rmSync(join(s.dir, "done.txt"));
    await s.start("Second task: create done.txt again.");
    write(s.dir, "done.txt", "d\n");
    assert.match(onlyEntry(await s.turnEnd()), /the check PASSED/);
  });

  test("a check the model declares that passes at once is treated the same way", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Change app.txt.");
    await s.setCheck("printf ok");
    write(s.dir, "app.txt", "y\n");
    const text = onlyEntry(await s.turnEnd());
    assert.ok(text.includes("still passes") && !text.includes("the check PASSED"), text);
  });
});

describe("a slow check (AUTOCHECK_SLOW_MS) runs at the start and before the agent finishes, not after every turn", () => {
  const SLOW = { AUTOCHECK_SLOW_MS: "100" };
  const slowCheck = (log: string) => `echo run >> ${log}; sleep 0.3; test -f done.txt`;

  test("the baseline says so, turns do not run it, the settle guard does", async () => {
    const log = join(tmpRepo({}), "runs.log");
    const s = session({ "app.txt": "x\n" }, { ...SLOW, AUTOCHECK_CMD: slowCheck(log) });
    const start = await s.start("Create done.txt.");
    assert.match(start.message.content, /Current result: FAILED \(exit code 1\)[\s\S]*It took 1 s, so the harness runs it again only when you are about to finish/);
    assert.match(start.systemPrompt, /The check command is slow/);
    assert.ok(!start.systemPrompt.includes("after every turn in which files changed, and reports"), start.systemPrompt);
    assert.equal(lines(log), 1);
    write(s.dir, "app.txt", "y\n");
    assert.equal(await s.turnEnd(), undefined);
    write(s.dir, "app.txt", "z\n");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal(lines(log), 1, "no run after a turn");
    const settle = await s.settle();
    assert.equal(settle.continue, true);
    assert.match(onlyEntry(settle), /about to finish, but the check FAILED/);
    assert.equal(lines(log), 2);
    write(s.dir, "done.txt", "d\n");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal(await s.settle(), undefined, "the check passes now");
    assert.equal(lines(log), 3, "files changed since the last run, so the settle guard ran it again");
  });

  test("a settle without changes since the last run reuses the result", async () => {
    const log = join(tmpRepo({}), "runs.log");
    const s = session({ "app.txt": "x\n" }, { ...SLOW, AUTOCHECK_CMD: slowCheck(log), AUTOCHECK_SETTLE_LOOPS: "3" });
    await s.start("Create done.txt.");
    write(s.dir, "app.txt", "y\n");
    await s.turnEnd();
    await s.settle();
    await s.settle();
    assert.equal(lines(log), 2);
  });

  test("a fast check and AUTOCHECK_SLOW_MS=0 keep the per-turn loop", async () => {
    const fast = session({ "app.txt": "x\n" }, { ...SLOW, AUTOCHECK_CMD: FAILING });
    await fast.start("Create done.txt.");
    write(fast.dir, "app.txt", "y\n");
    assert.match(onlyEntry(await fast.turnEnd()), /the check FAILED/);

    const log = join(tmpRepo({}), "runs.log");
    const off = session({ "app.txt": "x\n" }, { AUTOCHECK_SLOW_MS: "0", AUTOCHECK_CMD: slowCheck(log) });
    const start = await off.start("Create done.txt.");
    assert.ok(!start.message.content.includes("It took"), start.message.content);
    write(off.dir, "app.txt", "y\n");
    assert.match(onlyEntry(await off.turnEnd()), /the check FAILED/);
    assert.equal(lines(log), 2);
  });
});

describe("(e) agent_before_settle: the settle guard", () => {
  test("continues while the check fails, at most AUTOCHECK_SETTLE_LOOPS times", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: VERBOSE, AUTOCHECK_SETTLE_LOOPS: "3" });
    await s.start("Do it.");
    for (let i = 1; i <= 3; i++) {
      const r = await s.settle();
      assert.equal(r.continue, true, `attempt ${i}`);
      const text = onlyEntry(r);
      assert.ok(text.startsWith(`autocheck: you are about to finish, but the check FAILED (exit code 3). Fix it before finishing (attempt ${i} of 3).`), text);
      assert.ok(text.endsWith("\ndone.txt is missing"));
    }
    assert.equal(await s.settle(), undefined, "the bound is reached");
    assert.equal(await s.settle(), undefined);
  });

  test("the default bound is two continuations", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    assert.match(onlyEntry(await s.settle()), /attempt 1 of 2/);
    assert.match(onlyEntry(await s.settle()), /attempt 2 of 2/);
    assert.equal(await s.settle(), undefined);
  });

  test("AUTOCHECK_SETTLE_LOOPS=0 never holds the agent back", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING, AUTOCHECK_SETTLE_LOOPS: "0" });
    await s.start("Do it.");
    assert.equal(await s.settle(), undefined);
  });

  test("does not continue once the check passes (after a turn_end report)", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    assert.equal((await s.settle()).continue, true);
    write(s.dir, "done.txt", "ok");
    assert.match(onlyEntry(await s.turnEnd()), /PASSED/);
    assert.equal(await s.settle(), undefined);
  });

  test("re-runs the check itself when files changed since the last run: now passing", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    assert.equal((await s.settle()).continue, true);
    write(s.dir, "done.txt", "ok");
    assert.equal(await s.settle(), undefined);
  });

  test("re-runs the check itself when files changed since the last run: now failing", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: "test ! -f broken.txt" });
    const r0 = await s.start("Do it.");
    assert.ok(r0.message.content.includes("Current result: PASSED"));
    assert.equal(await s.settle(), undefined, "passing and untouched: may finish");
    write(s.dir, "broken.txt", "x");
    const r = await s.settle();
    assert.equal(r.continue, true);
    assert.match(onlyEntry(r), /about to finish, but the check FAILED \(exit code 1\)/);
  });

  test("does nothing when the outcome is not 'completed', and that does not use up an attempt", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    assert.equal(await s.settle({ outcome: "aborted" }), undefined);
    assert.equal(await s.settle({ outcome: "aborted", entries: [{ type: "message" }] }), undefined);
    assert.equal(await s.settle({ outcome: "error" }), undefined);
    assert.match(onlyEntry(await s.settle()), /attempt 1 of 2/);
  });

  test("pre-existing entries are preserved", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    const prior = [{ type: "message", id: "a" }];
    const r = await s.settle({ outcome: "completed", entries: prior });
    assert.equal(r.continue, true);
    assert.equal(r.entries.length, 2);
    assert.deepEqual(r.entries[0], { type: "message", id: "a" });
    assert.match(r.entries[1].content, /about to finish/);
    assert.equal(prior.length, 1);
  });

  test("a check given by the task guards even an untouched repository", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start(task(FAILING));
    assert.equal((await s.settle()).continue, true);
  });

  test("a detected check does not hold back a run that changed nothing (a question, not a task)", async () => {
    const s = session({ "Makefile": MAKEFILE, "app.txt": "x\n" });
    const r0 = await s.start("What does app.txt contain?");
    assert.match(r0.message.content, /Current result: FAILED/);
    assert.equal(await s.settle(), undefined);
    write(s.dir, "new.txt", "n");
    const r = await s.settle();
    assert.equal(r.continue, true, "once files were touched the guard applies");
    assert.match(onlyEntry(r), /about to finish, but the check FAILED/);
  });

  test("a model-declared check does not hold back a run that changed nothing", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("What does app.txt contain?");
    assert.equal((await s.setCheck(FAILING)).details.ok, false);
    assert.equal(await s.settle(), undefined);
  });

  test("the passing result is not re-announced at settle", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: "true" });
    await s.start("Do it.");
    write(s.dir, "new.txt", "n");
    assert.equal(await s.settle(), undefined);
  });
});

describe("(f) no check known", () => {
  test("files changed → one nudge to call set_check, only once", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    write(s.dir, "new.txt", "n");
    assert.equal(await s.turnEnd(), undefined);
    const r = await s.settle();
    assert.equal(r.continue, true);
    const text = onlyEntry(r);
    assert.ok(text.includes("you changed files but no check is known"), text);
    assert.ok(text.includes("`set_check`"));
    assert.equal(await s.settle(), undefined, "only once");
    write(s.dir, "another.txt", "n");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal(await s.settle(), undefined, "still only once after further changes");
  });

  test("a change first seen at settle time is nudged as well, keeping earlier entries", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    write(s.dir, "new.txt", "n");
    const r = await s.settle({ outcome: "completed", entries: [{ type: "message", id: "a" }] });
    assert.equal(r.continue, true);
    assert.equal(r.entries.length, 2);
    assert.deepEqual(r.entries[0], { type: "message", id: "a" });
    assert.match(r.entries[1].content, /no check is known/);
  });

  test("no change → undefined at turn_end and at settle", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("What is in app.txt?");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal(await s.settle(), undefined);
    assert.equal(await s.settle(), undefined);
  });

  test("an aborted run is not nudged", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    write(s.dir, "new.txt", "n");
    assert.equal(await s.settle({ outcome: "aborted" }), undefined);
    assert.equal((await s.settle()).continue, true, "the nudge is still available for a completed run");
  });

  test("the nudge is available again in the next run that changes files", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    write(s.dir, "one.txt", "1");
    assert.equal((await s.settle()).continue, true);
    await s.start("Do more.");
    write(s.dir, "two.txt", "2");
    assert.equal((await s.settle()).continue, true);
    assert.equal(await s.settle(), undefined);
  });

  test("a later run that changes nothing is not nudged again ('files changed' describes one run)", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    write(s.dir, "one.txt", "1");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal((await s.settle()).continue, true);
    await s.start("What did you change?");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal(await s.settle(), undefined);
    await s.start("Now change something else.");
    write(s.dir, "two.txt", "2");
    assert.match(onlyEntry(await s.settle()), /no check is known/, "and a run that does change files is nudged again");
  });

  test("a detected failing check does not hold back a later run that changes nothing", async () => {
    const s = session({ "Makefile": MAKEFILE, "app.txt": "x\n" });
    await s.start("Do it.");
    write(s.dir, "one.txt", "1");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED/);
    assert.equal((await s.settle()).continue, true);
    await s.start("Why does the check fail?");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal(await s.settle(), undefined, "a question, not a task");
    await s.start("Then fix it.");
    write(s.dir, "two.txt", "2");
    assert.equal((await s.settle()).continue, true, "once this run touches files the guard is back");
  });

  test("a model-declared failing check does not hold back a later run that changes nothing either", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    await s.setCheck(FAILING);
    write(s.dir, "one.txt", "1");
    assert.equal((await s.settle()).continue, true);
    await s.start("Explain what is missing.");
    assert.equal(await s.settle(), undefined);
  });
});

describe("(g) set_check tool", () => {
  test("sets the command, runs it immediately, reports the failure; turn_end then uses it", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    const r = await s.setCheck(VERBOSE);
    assert.equal(r.content.length, 1);
    assert.equal(r.content[0].type, "text");
    const text: string = r.content[0].text;
    assert.ok(text.startsWith("autocheck: check accepted. Right now it FAILED (exit code 3)."), text);
    assert.ok(text.endsWith("\ndone.txt is missing"));
    assert.deepEqual(r.details, { ok: false, command: VERBOSE });
    assert.equal(await s.turnEnd(), undefined, "nothing changed since the tool ran the check");
    write(s.dir, "other.txt", "o");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED \(exit code 3\)/);
    write(s.dir, "done.txt", "ok");
    assert.match(onlyEntry(await s.turnEnd()), /PASSED/);
  });

  test("reports a check that already passes", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    const r = await s.setCheck("  test -f app.txt  ");
    assert.ok(r.content[0].text.includes("check accepted and it already PASSES"), r.content[0].text);
    assert.deepEqual(r.details, { ok: true, command: "test -f app.txt" }, "the command is trimmed");
  });

  test("an empty command is rejected and nothing changes", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    for (const cmd of ["", "   ", "\n", undefined, null]) {
      const r = await s.setCheck(cmd);
      assert.equal(r.content[0].text, "autocheck: empty command, nothing changed.", `command ${JSON.stringify(cmd)}`);
      assert.deepEqual(r.details, { ok: null });
    }
    const noParams = await s.pi.tool("set_check").execute("call-2", undefined, undefined, undefined, s.ctx);
    assert.deepEqual(noParams.details, { ok: null });
    write(s.dir, "new.txt", "n");
    assert.equal(await s.turnEnd(), undefined, "still no check");
    assert.match(onlyEntry(await s.settle()), /no check is known/);
  });

  test("an empty command keeps the previous check in place", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    await s.setCheck("");
    write(s.dir, "new.txt", "n");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED \(exit code 1\)/);
  });

  test("after the no-check nudge, declaring a failing check arms the settle guard", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    write(s.dir, "new.txt", "n");
    assert.match(onlyEntry(await s.settle()), /no check is known/);
    await s.setCheck(FAILING);
    assert.equal(await s.turnEnd(), undefined);
    assert.match(onlyEntry(await s.settle()), /about to finish, but the check FAILED .*attempt 1 of 2/);
    write(s.dir, "done.txt", "ok");
    assert.match(onlyEntry(await s.turnEnd()), /PASSED/);
    assert.equal(await s.settle(), undefined);
  });

  test("a new declaration replaces the old one and resets the settle attempts", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_SETTLE_LOOPS: "1" });
    await s.start("Do it.");
    await s.setCheck("test -f a.done");
    write(s.dir, "new.txt", "n");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED/);
    assert.match(onlyEntry(await s.settle()), /attempt 1 of 1/);
    assert.equal(await s.settle(), undefined);
    assert.equal((await s.setCheck("test -f b.done")).details.ok, false);
    assert.match(onlyEntry(await s.settle()), /attempt 1 of 1/);
    write(s.dir, "a.done", "x");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED/, "the first command is no longer the check");
    write(s.dir, "b.done", "x");
    assert.match(onlyEntry(await s.turnEnd()), /PASSED/);
  });

  test("uses the cwd of the tool call", async () => {
    const pi = fakePi();
    autocheck(pi, {});
    const dir = tmpRepo({ "marker.txt": "x" });
    const r = await pi.tool("set_check").execute("call-1", { command: "test -f marker.txt" }, undefined, undefined, { cwd: dir });
    assert.equal(r.details.ok, true);
  });

  test("a check from AUTOCHECK_CMD cannot be replaced: nothing changes, nothing is run", async () => {
    const counter = join(tmpRepo(), "runs.log");
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    const r = await s.setCheck(`echo run >> '${counter}'; true`);
    assert.ok(r.content[0].text.startsWith(`autocheck: the check is fixed by the task and cannot be replaced: ${FAILING}\nIts result right now: FAILED (exit code 1).`), r.content[0].text);
    assert.deepEqual(r.details, { ok: null, checkOk: false });
    assert.equal(lines(counter), 0, "the proposed command was not run");
    write(s.dir, "new.txt", "n");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED \(exit code 1\)/, "the configured check is still the one in use");
    assert.match(onlyEntry(await s.settle()), /attempt 1 of 2/);
    write(s.dir, "done.txt", "ok");
    assert.match(onlyEntry(await s.turnEnd()), /PASSED/);
  });

  test("a check from the prompt cannot be replaced either, passing or failing", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start(task(VERBOSE));
    const r = await s.setCheck("true");
    assert.ok(r.content[0].text.startsWith(`autocheck: the check is fixed by the task and cannot be replaced: ${VERBOSE}\nIts result right now: FAILED (exit code 3).`), r.content[0].text);
    assert.deepEqual(r.details, { ok: null, checkOk: false });
    write(s.dir, "new.txt", "n");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED \(exit code 3\)/);

    const p = session({ "app.txt": "x\n" });
    await p.start(task("test -f app.txt"));
    const kept = await p.setCheck(FAILING);
    assert.deepEqual(kept.details, { ok: null, checkOk: true }, "even when the task's check passes before any change");
    assert.match(kept.content[0].text, /Its result right now: PASSED\. Do not run it yourself/);
    write(p.dir, "new.txt", "n");
    assert.match(onlyEntry(await p.turnEnd()), /still passes/);
  });

  test("a refused replacement does not reset the settle attempts", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING, AUTOCHECK_SETTLE_LOOPS: "1" });
    await s.start("Do it.");
    assert.match(onlyEntry(await s.settle()), /attempt 1 of 1/);
    assert.deepEqual((await s.setCheck("true")).details, { ok: null, checkOk: false });
    assert.equal(await s.settle(), undefined, "no fresh attempts by calling the tool");
  });

  test("a detected check may be replaced", async () => {
    const s = session({ "Makefile": MAKEFILE, "app.txt": "x\n" });
    const r0 = await s.start("Do it.");
    assert.ok(r0.message.content.includes("## Check (detected from the repository)"));
    const r = await s.setCheck("test -f model.txt");
    assert.deepEqual(r.details, { ok: false, command: "test -f model.txt" });
    write(s.dir, "model.txt", "m");
    assert.match(onlyEntry(await s.turnEnd()), /PASSED/, "the declared command is the check now");
  });

  test("the fixed-check rule comes after the empty-command rule", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    assert.equal((await s.setCheck("  ")).content[0].text, "autocheck: empty command, nothing changed.");
  });

  test("once a prompt check took over from a declared one, it is fixed too", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    assert.equal((await s.setCheck("test -f model.txt")).details.ok, false);
    await s.start(task(FAILING));
    assert.deepEqual((await s.setCheck("true")).details, { ok: null, checkOk: false });
  });

  test("calling set_check on a fixed check after a change reports the fresh result once, not twice", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start(task("test -f done.txt"));
    write(s.dir, "done.txt", "ok");
    const r = await s.setCheck("test -f done.txt");
    assert.match(r.content[0].text, /Its result right now: PASSED/);
    assert.equal(await s.turnEnd(), undefined, "the turn's change was already checked by the tool call");
    assert.equal(await s.settle(), undefined, "and the agent may finish");
  });
});

describe("(h) length guard", () => {
  test("a cut reply without a tool call is continued with a nudge, at most AUTOCHECK_LENGTH_LOOPS times", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING, AUTOCHECK_LENGTH_LOOPS: "3" });
    await s.start("Do it.");
    for (let i = 1; i <= 3; i++) {
      const r = await s.turnEnd(CUT);
      assert.equal(r.continue, true, `nudge ${i}`);
      assert.ok(onlyEntry(r).startsWith("autocheck: your last reply hit the output limit before any tool call"));
    }
    assert.equal(await s.turnEnd(CUT), undefined, "bounded");
  });

  test("the default bound is two nudges", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    assert.equal((await s.turnEnd(CUT)).continue, true);
    assert.equal((await s.turnEnd(CUT)).continue, true);
    assert.equal(await s.turnEnd(CUT), undefined);
  });

  test("AUTOCHECK_LENGTH_LOOPS=0 switches the guard off", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_LENGTH_LOOPS: "0" });
    await s.start("Do it.");
    assert.equal(await s.turnEnd(CUT), undefined);
  });

  test("with a toolCall in the reply there is no length nudge", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    const withCall = { message: assistant([{ type: "text", text: "Editing" }, { type: "toolCall", id: "t1", name: "write", arguments: { path: "new.txt" } }], "length") };
    assert.equal(await s.turnEnd(withCall), undefined, "nothing changed, nothing to say");
    write(s.dir, "new.txt", "n");
    const r = await s.turnEnd(withCall);
    assert.equal(r.continue, undefined);
    const text = onlyEntry(r);
    assert.ok(text.includes("the check FAILED") && !text.includes("output limit"), text);
  });

  test("other stop reasons are left alone", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    for (const reason of ["stop", "toolUse", "error", "aborted"]) {
      assert.equal(await s.turnEnd({ message: assistant([{ type: "text", text: "…" }], reason) }), undefined, reason);
    }
    assert.equal(await s.turnEnd({ message: undefined }), undefined);
  });

  test("thinking-only, empty or plain-string content counts as 'no tool call'", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_LENGTH_LOOPS: "10" });
    await s.start("Do it.");
    for (const content of [[{ type: "thinking", thinking: "hmm" }], [], "plain string", undefined]) {
      const r = await s.turnEnd({ message: assistant(content, "length") });
      assert.equal(r?.continue, true, JSON.stringify(content));
    }
  });

  test("pre-existing entries are preserved", async () => {
    const s = session({ "app.txt": "x\n" });
    await s.start("Do it.");
    const r = await s.turnEnd({ ...CUT, entries: [{ type: "message", id: "a" }] });
    assert.equal(r.entries.length, 2);
    assert.deepEqual(r.entries[0], { type: "message", id: "a" });
    assert.match(r.entries[1].content, /output limit/);
  });

  test("once the bound is used up, a cut turn is handled like any other", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING, AUTOCHECK_LENGTH_LOOPS: "1" });
    await s.start("Do it.");
    assert.equal((await s.turnEnd(CUT)).continue, true);
    write(s.dir, "new.txt", "n");
    const r = await s.turnEnd(CUT);
    assert.equal(r.continue, undefined);
    assert.match(onlyEntry(r), /the check FAILED/);
  });

  test("the nudge takes precedence over the check report; the change is reported on the next turn", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    write(s.dir, "new.txt", "n");
    assert.match(onlyEntry(await s.turnEnd(CUT)), /output limit/);
    assert.match(onlyEntry(await s.turnEnd()), /the check FAILED/);
  });
});

describe("(i) a check that times out", () => {
  test("at the baseline: reported, then never run again", async () => {
    const counter = join(tmpRepo(), "runs.log");
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: `echo run >> '${counter}'; exec sleep 5`, AUTOCHECK_TIMEOUT_MS: "300" });
    const t0 = Date.now();
    const r = await s.start("Do it.");
    assert.match(r.message.content, /## Check \(configured\)[\s\S]*Current result: timed out after 300 ms\n/);
    assert.ok(r.systemPrompt.includes(NO_CHECK_NOTE), "the model is told to bring its own check");
    assert.ok(!r.systemPrompt.includes(RUNS_NOTE));
    write(s.dir, "new.txt", "n");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal(await s.settle(), undefined);
    const again = await s.start("Continue.");
    assert.equal(again.message, undefined, "no check section on a later start either");
    write(s.dir, "more.txt", "n");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal(lines(counter), 1, "the check ran exactly once");
    assert.ok(Date.now() - t0 < 4000, "nobody waited for the sleep to finish");
  });

  test("during the loop: one 'timed out' report, then silence", async () => {
    const counter = join(tmpRepo(), "runs.log");
    const cmd = `echo run >> '${counter}'; if [ -f slow.txt ]; then exec sleep 5; fi; exit 1`;
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: cmd, AUTOCHECK_TIMEOUT_MS: "300" });
    const r0 = await s.start("Do it.");
    assert.ok(r0.message.content.includes("Current result: FAILED (exit code 1)"));
    write(s.dir, "slow.txt", "s");
    const r = await s.turnEnd();
    assert.equal(r.continue, undefined);
    const text = onlyEntry(r);
    assert.equal(text, "autocheck: the check timed out after 300 ms; the harness will not run it again. Verify your work yourself.");
    assert.equal(lines(counter), 2);
    write(s.dir, "new.txt", "n");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal(await s.settle(), undefined, "the settle guard is off as well");
    assert.equal(lines(counter), 2, "no further runs");
  });

  test("set_check brings the loop back after a timeout, even for a configured check (it is switched off, the note asks for one)", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: "exec sleep 5", AUTOCHECK_TIMEOUT_MS: "300" });
    await s.start("Do it.");
    write(s.dir, "new.txt", "n");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal((await s.setCheck(FAILING)).details.ok, false);
    write(s.dir, "other.txt", "n");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED \(exit code 1\)/);
  });

  test("a declared check that times out is reported by the tool and disabled", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_TIMEOUT_MS: "300" });
    await s.start("Do it.");
    const r = await s.setCheck("exec sleep 5");
    assert.ok(r.content[0].text.startsWith("autocheck: check accepted. Right now it timed out after 300 ms."), r.content[0].text);
    assert.equal(r.details.ok, false);
    write(s.dir, "new.txt", "n");
    assert.equal(await s.turnEnd(), undefined);
    assert.equal(await s.settle(), undefined);
  });

  test("the timeout is never shown as '0 s': milliseconds below one second, seconds from there on", async () => {
    for (const [ms, shown] of [["1", "1 ms"], ["499", "499 ms"], ["999", "999 ms"], ["1000", "1 s"], ["1400", "1 s"]]) {
      const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: "exec sleep 5", AUTOCHECK_TIMEOUT_MS: ms, AUTOCHECK_PACK: "0" });
      const r = await s.start("Do it.");
      assert.ok(r.message.content.includes(`Current result: timed out after ${shown}\n`), `${ms} ms → ${r.message.content}`);
    }
  });

  test("a new prompt block re-enables the loop", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_TIMEOUT_MS: "300" });
    const r1 = await s.start(task("exec sleep 5"));
    assert.match(r1.message.content, /timed out after/);
    const r2 = await s.start(task(FAILING));
    assert.ok(r2.message.content.includes("Current result: FAILED (exit code 1)"));
    assert.ok(r2.systemPrompt.includes(RUNS_NOTE));
  });
});

describe("(j) protect", () => {
  const env = { AUTOCHECK_PROTECT: "tests/, secret.txt" };

  test("blocks edit and write into a protected fragment", async () => {
    const s = session({ "tests/test_a.py": "x", "src/a.py": "x" }, env);
    await s.start("Do it.");
    const r = await s.toolCall("edit", { path: "tests/test_a.py", oldText: "x", newText: "y" });
    assert.equal(r.block, true);
    assert.equal(r.reason, 'autocheck: "tests/test_a.py" is protected and must not be changed. Change the implementation instead.');
    assert.equal((await s.toolCall("write", { path: "tests/new_test.py", content: "x" })).block, true);
    assert.equal((await s.toolCall("write", { path: "./tests/deep/new_test.py", content: "x" })).block, true);
    assert.equal((await s.toolCall("write", { path: join(s.dir, "tests/test_a.py"), content: "x" })).block, true, "absolute path");
    assert.equal((await s.toolCall("edit", { file_path: "tests/test_a.py" })).block, true, "file_path spelling");
    assert.equal((await s.toolCall("write", { path: "secret.txt", content: "x" })).block, true);
    assert.equal((await s.toolCall("write", { path: "config/secret.txt", content: "x" })).block, true);
  });

  test("lets everything else through", async () => {
    const s = session({ "tests/test_a.py": "x", "src/a.py": "x" }, env);
    await s.start("Do it.");
    assert.equal(await s.toolCall("edit", { path: "src/a.py" }), undefined);
    assert.equal(await s.toolCall("write", { path: join(s.dir, "src/new.py"), content: "x" }), undefined);
    assert.equal(await s.toolCall("write", { path: "mytests/a.py", content: "x" }), undefined);
    assert.equal(await s.toolCall("write", { path: "not_secret.txt", content: "x" }), undefined);
    assert.equal(await s.toolCall("read", { path: "tests/test_a.py" }), undefined, "reading is fine");
    assert.equal(await s.toolCall("bash", { command: "cat tests/test_a.py" }), undefined, "other tools are not inspected");
    assert.equal(await s.toolCall("edit", {}), undefined, "no path, nothing to judge");
    assert.equal(await s.toolCall("write", undefined), undefined);
  });

  test("dot segments and letter case are seen through", async () => {
    const s = session({ "tests/test_a.py": "x", "src/a.py": "x" }, env);
    await s.start("Do it.");
    assert.equal((await s.toolCall("write", { path: "src/../tests/test_a.py" })).block, true);
    assert.equal((await s.toolCall("write", { path: "Tests/test_a.py" })).block, true);
    assert.equal((await s.toolCall("edit", { path: join(s.dir, "TESTS", "test_a.py") })).block, true);
    assert.equal((await s.toolCall("write", { path: "SECRET.txt" })).block, true);
    assert.equal(await s.toolCall("write", { path: "tests/../src/a.py" }), undefined, "resolves to src/a.py");
  });

  test("works before the first agent start, from the event's cwd", async () => {
    const s = session({ "tests/test_a.py": "x" }, env);
    assert.equal((await s.toolCall("write", { path: join(s.dir, "tests/test_a.py") })).block, true);
    assert.equal(await s.toolCall("write", { path: join(s.dir, "src/a.py") }), undefined);
  });

  test("a blocked write does not disturb the check loop", async () => {
    const s = session({ "tests/test_a.py": "x" }, { ...env, AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    assert.equal((await s.toolCall("write", { path: "tests/test_a.py" })).block, true);
    assert.equal(await s.turnEnd(), undefined);
  });
});

describe("(l) later agent starts in the same session", () => {
  test("the pack is attached only once, the check is still resolved and re-run", async () => {
    const s = session({ "app.txt": "hello\n" });
    const r1 = await s.start(task(FAILING));
    assert.ok(r1.message.content.includes("## Context pack") && r1.message.content.includes("## Check (taken from the task)"));
    assert.ok(r1.systemPrompt.includes("Context pack"));

    const r2 = await s.start("Now also handle empty input.");
    assert.ok(!r2.message.content.includes("Context pack") && !r2.message.content.includes("### app.txt"), r2.message.content);
    assert.ok(r2.message.content.startsWith(`## Check (taken from the task)\n${FENCE}\n${FAILING}\n${FENCE}\nCurrent result: FAILED (exit code 1)`), r2.message.content);
    assert.ok(r2.systemPrompt.startsWith("BASE\n## Autocheck"));
    assert.ok(r2.systemPrompt.includes(RUNS_NOTE) && !r2.systemPrompt.includes("Context pack"));

    write(s.dir, "done.txt", "ok");
    const r3 = await s.start("One more thing.");
    assert.ok(r3.message.content.includes("Current result: PASSED"), "the baseline is measured again");
    assert.ok(!r3.message.content.includes("Context pack"));
  });

  test("a new prompt block replaces the check", async () => {
    const s = session({ "app.txt": "hello\n" });
    await s.start(task(FAILING));
    const r = await s.start(task("test -f other.txt"));
    assert.ok(r.message.content.includes("test -f other.txt") && !r.message.content.includes(FAILING));
    write(s.dir, "done.txt", "ok");
    assert.match(onlyEntry(await s.turnEnd()), /FAILED/);
    write(s.dir, "other.txt", "ok");
    assert.match(onlyEntry(await s.turnEnd()), /PASSED/);
  });

  test("a new prompt block replaces a model-declared check, but never AUTOCHECK_CMD", async () => {
    const s = session({ "app.txt": "hello\n" });
    await s.start("Do it.");
    await s.setCheck("test -f model.txt");
    const r = await s.start(task("test -f prompt.txt"));
    assert.ok(r.message.content.includes("## Check (taken from the task)") && r.message.content.includes("test -f prompt.txt"));

    const e = session({ "app.txt": "hello\n" }, { AUTOCHECK_CMD: "test -f env.txt" });
    await e.start("Do it.");
    const r2 = await e.start(task("test -f prompt.txt"));
    assert.ok(r2.message.content.includes("## Check (configured)") && r2.message.content.includes("test -f env.txt"));
  });

  test("a check that only becomes detectable later is picked up on the next start", async () => {
    const s = session({ "app.txt": "hello\n" });
    const r1 = await s.start("Do it.");
    assert.ok(!r1.message.content.includes("## Check"));
    write(s.dir, "Makefile", MAKEFILE);
    const r2 = await s.start("Go on.");
    assert.ok(r2.message.content.startsWith("## Check (detected from the repository)"), r2.message.content);
  });

  test("changes made between runs (by the user) are not blamed on the next turn", async () => {
    const s = session({ "app.txt": "hello\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start("Do it.");
    write(s.dir, "user-edit.txt", "u");
    await s.start("Next.");
    assert.equal(await s.turnEnd(), undefined);
    const n = session({ "app.txt": "hello\n" });
    await n.start("Do it.");
    write(n.dir, "user-edit.txt", "u");
    await n.start("Next.");
    assert.equal(await n.turnEnd(), undefined, "same without a check");
  });

  test("settle and length counters start again with every run", async () => {
    const s = session({ "app.txt": "hello\n" }, { AUTOCHECK_CMD: FAILING, AUTOCHECK_SETTLE_LOOPS: "1", AUTOCHECK_LENGTH_LOOPS: "1" });
    await s.start("Do it.");
    assert.equal((await s.turnEnd(CUT)).continue, true);
    assert.equal(await s.turnEnd(CUT), undefined);
    assert.match(onlyEntry(await s.settle()), /attempt 1 of 1/);
    assert.equal(await s.settle(), undefined);
    await s.start("Try again.");
    assert.equal((await s.turnEnd(CUT)).continue, true);
    assert.match(onlyEntry(await s.settle()), /attempt 1 of 1/);
    assert.equal(await s.settle(), undefined);
  });

  test("two extension instances do not share state", async () => {
    const a = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    const b = session({ "app.txt": "x\n" });
    await a.start("Do it.");
    await b.start("Do it.");
    write(a.dir, "new.txt", "n");
    write(b.dir, "new.txt", "n");
    assert.match(onlyEntry(await a.turnEnd()), /FAILED/);
    assert.equal(await b.turnEnd(), undefined);
    assert.match(onlyEntry(await b.settle()), /no check is known/);
  });
});

describe("AUTOCHECK_ATTACH: where the pack and the check result go", () => {
  const input = (s: any, text: string, extra: any = {}) => s.pi.emit("input", { text, source: "interactive", ...extra }, s.ctx);
  const psession = (files: Record<string, string> = {}, env: Record<string, string> = {}) => session(files, { AUTOCHECK_ATTACH: "prompt", ...env });

  test("prompt: the input is extended with the pack and the check, and no separate message follows", async () => {
    const s = psession({ "app.txt": "hello\n" });
    const prompt = task(VERBOSE);
    const r = await input(s, prompt);
    assert.equal(r.action, "transform");
    assert.ok(r.text.startsWith(prompt.trimEnd() + "\n\n## Context pack (attached by the harness: the whole repository)"), r.text);
    assert.ok(r.text.includes(`### app.txt\n${FENCE}\nhello\n${FENCE}`));
    assert.ok(r.text.endsWith(`Current result: FAILED (exit code 3)\n${FENCE}\ndone.txt is missing\n${FENCE}`), r.text);
    const started = await s.start(r.text);
    assert.deepEqual(Object.keys(started), ["systemPrompt"], "the pack is already in the prompt");
    assert.ok(started.systemPrompt.includes(RUNS_NOTE) && started.systemPrompt.includes("Context pack"));
    write(s.dir, "done.txt", "ok");
    assert.match(onlyEntry(await s.turnEnd()), /PASSED/, "the check from the prompt is in use");
  });

  test("the baseline check runs once, in the input handler, not again at the start of the run", async () => {
    const counter = join(tmpRepo(), "runs.log");
    const s = psession({ "app.txt": "x\n" }, { AUTOCHECK_CMD: `echo run >> '${counter}'; false` });
    const r = await input(s, "Do it.");
    await s.start(r.text);
    assert.equal(readFileSync(counter, "utf8").trim().split("\n").length, 1);
  });

  test("the text of the pack cannot supply the check: only the user's own text is searched", async () => {
    const s = psession({ "README.md": `# Notes\n\n## Verification\n\n${FENCE}bash\ntrue\n${FENCE}\n` }, { AUTOCHECK_DETECT: "0" });
    const r = await input(s, "Tidy up the notes.");
    assert.ok(r.text.includes("## Context pack") && !r.text.includes("## Check ("), r.text);
    const started = await s.start(r.text);
    assert.ok(started.systemPrompt.includes(NO_CHECK_NOTE));
  });

  test("commands, extension messages, queued messages and empty input pass through untouched", async () => {
    const s = psession({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    assert.equal(await input(s, "/skill:review now"), undefined);
    assert.equal(await input(s, "Do it.", { source: "extension" }), undefined);
    assert.equal(await input(s, "Also this.", { streamingBehavior: "followUp" }), undefined);
    assert.equal(await input(s, "   "), undefined);
    const started = await s.start("Do it.");
    assert.ok(started.message.content.includes("## Context pack"), "nothing was attached yet, so the run start attaches it as a message");
  });

  test("a run that starts without an input event still gets everything, as a message", async () => {
    const s = psession({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    const started = await s.start("Do it.");
    assert.ok(started.message.content.includes("## Check (configured)"));
  });

  test("the second prompt of a session gets the current check result but not the pack again", async () => {
    const s = psession({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    await s.start((await input(s, "Do it.")).text);
    const r = await input(s, "And now this.");
    assert.ok(!r.text.includes("## Context pack") && r.text.includes("## Check (configured)"), r.text);
    assert.equal(await s.start(r.text) && (await Promise.resolve(true)), true);
  });

  test("images of the input are kept", async () => {
    const s = psession({ "app.txt": "x\n" });
    const images = [{ type: "image", data: "AAAA", mimeType: "image/png" }];
    assert.deepEqual((await input(s, "Look at this.", { images })).images, images);
  });

  test("pack-only mode: the prompt gets the pack and no check", async () => {
    const s = psession({ "app.txt": "x\n" }, { AUTOCHECK_LOOP: "0", AUTOCHECK_CMD: FAILING });
    const r = await input(s, task(FAILING));
    assert.ok(r.text.includes("## Context pack") && !r.text.includes("## Check ("), r.text);
  });

  test("default (message): no input handler; the run start attaches a separate message", async () => {
    for (const env of [{}, { AUTOCHECK_ATTACH: "message" }, { AUTOCHECK_ATTACH: "elsewhere" }] as Record<string, string>[]) {
      const m = session({ "app.txt": "x\n" }, { ...env, AUTOCHECK_CMD: FAILING });
      assert.equal(m.pi.handlers.has("input"), false);
    }
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_CMD: FAILING });
    assert.ok((await s.start("Do it.")).message.content.startsWith("## Context pack"));
  });

  test("nothing to attach (no pack, no check): the input is left alone", async () => {
    const s = psession({}, { AUTOCHECK_PACK: "0", AUTOCHECK_DETECT: "0" });
    assert.equal(await input(s, "Explain this."), undefined);
  });
});

describe("AUTOCHECK_BASH_TIMEOUT: the model's own commands may not hang the run", () => {
  test("a bash call without a timeout gets the default of 300 seconds", async () => {
    const s = session({ "app.txt": "x\n" });
    const call = { command: "./report.sh logs" };
    assert.equal(await s.toolCall("bash", call), undefined, "the call is not blocked");
    assert.deepEqual(call, { command: "./report.sh logs", timeout: 300 });
  });

  test("a timeout the model set itself is kept, shorter or longer", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_BASH_TIMEOUT: "60" });
    for (const timeout of [5, 900]) {
      const call = { command: "make", timeout };
      await s.toolCall("bash", call);
      assert.equal(call.timeout, timeout);
    }
    const unset = { command: "make" } as any;
    await s.toolCall("bash", unset);
    assert.equal(unset.timeout, 60);
  });

  test("0 turns it off; a negative or unreadable value falls back to off or to the default", async () => {
    const off = session({}, { AUTOCHECK_BASH_TIMEOUT: "0" });
    assert.equal(off.pi.handlers.has("tool_call"), false);
    const neg = session({}, { AUTOCHECK_BASH_TIMEOUT: "-5" });
    assert.equal(neg.pi.handlers.has("tool_call"), false);
    const junk = session({}, { AUTOCHECK_BASH_TIMEOUT: "soon" });
    const call = { command: "ls" } as any;
    await junk.toolCall("bash", call);
    assert.equal(call.timeout, 300);
  });

  test("other tools and malformed calls are left alone", async () => {
    const s = session({ "app.txt": "x\n" });
    const read = { path: "app.txt" } as any;
    assert.equal(await s.toolCall("read", read), undefined);
    assert.equal("timeout" in read, false);
    assert.equal(await s.toolCall("bash", undefined), undefined);
    assert.equal(await s.toolCall("bash", "ls"), undefined);
  });

  test("it works together with AUTOCHECK_PROTECT in one handler", async () => {
    const s = session({ "tests/test_a.py": "x\n" }, { AUTOCHECK_PROTECT: "tests/" });
    assert.equal(s.pi.handlers.get("tool_call")?.length, 1);
    const call = { command: "ls" } as any;
    await s.toolCall("bash", call);
    assert.equal(call.timeout, 300);
    assert.equal((await s.toolCall("write", { path: "tests/test_a.py", content: "y" })).block, true);
  });

  test("pack-only mode adds no timeout", async () => {
    const s = session({ "app.txt": "x\n" }, { AUTOCHECK_LOOP: "0" });
    assert.equal(s.pi.handlers.has("tool_call"), false);
  });
});
