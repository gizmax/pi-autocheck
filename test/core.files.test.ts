// core.ts: loadConfig, listFiles, isTextFile, fingerprint
import assert from "node:assert/strict";
import { chmodSync, mkdirSync, rmSync, symlinkSync, utimesSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { after, describe, test } from "node:test";
import { IGNORE_DIRS, fingerprint, isTextFile, listFiles, loadConfig } from "../src/core.ts";
import { cleanup, git, hasCommand, shiftMtime, tmpRepo, write } from "./helpers.ts";

after(cleanup);

const HAS_GIT = hasCommand("git");
const NO_GIT = HAS_GIT ? false : "git is not available";

describe("loadConfig", () => {
  test("defaults for an empty environment", () => {
    assert.deepEqual(loadConfig({}), {
      check: "", fromPrompt: true, detect: true, pack: true, packBytes: 60000, packFileBytes: 16000,
      settleLoops: 2, lengthLoops: 2, timeoutMs: 120000, slowMs: 30000, tailLines: 25, tailChars: 2500, protect: [], systemNote: true, loop: true, attach: "message", bashTimeoutS: 300,
    });
  });

  test("every variable is parsed", () => {
    assert.deepEqual(loadConfig({
      AUTOCHECK_CMD: "  make test  ", AUTOCHECK_FROM_PROMPT: "0", AUTOCHECK_DETECT: "false", AUTOCHECK_PACK: "off",
      AUTOCHECK_PACK_BYTES: "1234", AUTOCHECK_PACK_FILE_BYTES: "99", AUTOCHECK_SETTLE_LOOPS: "5", AUTOCHECK_LENGTH_LOOPS: "7",
      AUTOCHECK_TIMEOUT_MS: "300", AUTOCHECK_TAIL_LINES: "3", AUTOCHECK_TAIL_CHARS: "40", AUTOCHECK_PROTECT: "tests/, docs/spec.md",
      AUTOCHECK_SYSTEM_NOTE: "no", AUTOCHECK_LOOP: "0", AUTOCHECK_ATTACH: " Prompt ", AUTOCHECK_BASH_TIMEOUT: "45", AUTOCHECK_SLOW_MS: "1500",
    }), {
      check: "make test", fromPrompt: false, detect: false, pack: false, packBytes: 1234, packFileBytes: 99,
      settleLoops: 5, lengthLoops: 7, timeoutMs: 300, slowMs: 1500, tailLines: 3, tailChars: 40, protect: ["tests/", "docs/spec.md"], systemNote: false, loop: false, attach: "prompt", bashTimeoutS: 45,
    });
  });

  test("flags: 0/false/off/no (any case) switch off, anything else switches on, empty keeps the default", () => {
    const all = (v: string | undefined) => {
      const c = loadConfig({ AUTOCHECK_PACK: v, AUTOCHECK_DETECT: v, AUTOCHECK_FROM_PROMPT: v, AUTOCHECK_SYSTEM_NOTE: v, AUTOCHECK_LOOP: v });
      return [c.pack, c.detect, c.fromPrompt, c.systemNote, c.loop];
    };
    for (const v of ["0", "false", "FALSE", "False", "off", "OFF", "no", "No"]) {
      assert.deepEqual(all(v), [false, false, false, false, false], `value ${JSON.stringify(v)}`);
    }
    for (const v of ["1", "true", "yes", "on", "anything", "00"]) {
      assert.deepEqual(all(v), [true, true, true, true, true], `value ${JSON.stringify(v)}`);
    }
    for (const v of ["", undefined]) assert.deepEqual(all(v), [true, true, true, true, true], `value ${JSON.stringify(v)}`);
  });

  test("flags: surrounding whitespace is ignored; a blank value keeps the default", () => {
    for (const v of ["0 ", " 0", " false ", "off\n", "\tno"]) {
      const c = loadConfig({ AUTOCHECK_PACK: v, AUTOCHECK_LOOP: v, AUTOCHECK_SYSTEM_NOTE: v });
      assert.deepEqual([c.pack, c.loop, c.systemNote], [false, false, false], `value ${JSON.stringify(v)}`);
    }
    for (const v of [" 1 ", " yes", "   ", "\n"]) {
      const c = loadConfig({ AUTOCHECK_PACK: v, AUTOCHECK_LOOP: v });
      assert.deepEqual([c.pack, c.loop], [true, true], `value ${JSON.stringify(v)}`);
    }
  });

  test("numbers: invalid or empty values fall back to the default, zero and exponents are accepted", () => {
    assert.equal(loadConfig({ AUTOCHECK_PACK_BYTES: "abc" }).packBytes, 60000);
    assert.equal(loadConfig({ AUTOCHECK_PACK_BYTES: "" }).packBytes, 60000);
    assert.equal(loadConfig({ AUTOCHECK_PACK_BYTES: "12px" }).packBytes, 60000);
    assert.equal(loadConfig({ AUTOCHECK_PACK_BYTES: "Infinity" }).packBytes, 60000);
    assert.equal(loadConfig({ AUTOCHECK_SETTLE_LOOPS: "0" }).settleLoops, 0);
    assert.equal(loadConfig({ AUTOCHECK_TIMEOUT_MS: "1e3" }).timeoutMs, 1000);
    assert.equal(loadConfig({ AUTOCHECK_TAIL_LINES: " 50 " }).tailLines, 50);
  });

  test("protect: comma separated, trimmed, empty items dropped", () => {
    assert.deepEqual(loadConfig({ AUTOCHECK_PROTECT: " tests/ , ,docs/x.md," }).protect, ["tests/", "docs/x.md"]);
    assert.deepEqual(loadConfig({ AUTOCHECK_PROTECT: " , " }).protect, []);
    assert.deepEqual(loadConfig({ AUTOCHECK_PROTECT: "" }).protect, []);
  });

  test("a blank AUTOCHECK_CMD means no explicit check", () => {
    assert.equal(loadConfig({ AUTOCHECK_CMD: "   " }).check, "");
  });

  test("reads process.env when called without an argument", () => {
    const before = process.env.AUTOCHECK_CMD;
    process.env.AUTOCHECK_CMD = "echo from-process-env";
    try {
      assert.equal(loadConfig().check, "echo from-process-env");
    } finally {
      if (before === undefined) delete process.env.AUTOCHECK_CMD; else process.env.AUTOCHECK_CMD = before;
    }
  });
});

describe("listFiles (tree walk)", () => {
  test("walks nested directories and returns sorted POSIX relative paths", () => {
    // upper case sorts before lower case (code-unit order); names differ in more than case, so APFS keeps them apart
    const root = tmpRepo({ "b.txt": "b", "a/z.txt": "z", "a.txt": "a", "Zeta.txt": "Z", "a/deep/er/x.py": "x" });
    assert.deepEqual(listFiles(root), ["Zeta.txt", "a.txt", "a/deep/er/x.py", "a/z.txt", "b.txt"]);
  });

  test("skips ignored directories at any depth", () => {
    const root = tmpRepo({
      "src/a.py": "a", "node_modules/pkg/index.js": "x", "src/__pycache__/a.pyc": "x", ".venv/bin/python": "x",
      "pkg/dist/out.js": "x", "pkg/build/o.o": "x", ".pytest_cache/v": "x", "pkg/keep.js": "k",
    });
    assert.deepEqual(listFiles(root), ["pkg/keep.js", "src/a.py"]);
  });

  test("every name in IGNORE_DIRS is skipped as a directory", () => {
    const files: Record<string, string> = { "keep.txt": "k" };
    for (const d of IGNORE_DIRS) if (d !== ".git") files[`${d}/inner.txt`] = "x";
    assert.deepEqual(listFiles(tmpRepo(files)), ["keep.txt"]);
  });

  test("a regular FILE named like an ignored directory is kept", () => {
    const root = tmpRepo({ "build": "#!/bin/sh\n", "env": "A=1\n", "scripts/out": "x" });
    assert.deepEqual(listFiles(root), ["build", "env", "scripts/out"]);
  });

  test("dotfiles are listed", () => {
    assert.deepEqual(listFiles(tmpRepo({ ".gitignore": "x", ".github/workflows/ci.yml": "x" })), [".github/workflows/ci.yml", ".gitignore"]);
  });

  test("max caps the number of returned files", () => {
    const files: Record<string, string> = {};
    for (let i = 0; i < 12; i++) files[`f${String(i).padStart(2, "0")}.txt`] = "x";
    const root = tmpRepo(files);
    assert.equal(listFiles(root).length, 12);
    assert.deepEqual(listFiles(root, 5), ["f00.txt", "f01.txt", "f02.txt", "f03.txt", "f04.txt"]);
    assert.deepEqual(listFiles(root, 0), []);
  });

  test("max keeps the first files in sorted order, like the git listing does",
    { todo: "known limitation (test/README.md): the walk fills `max` in directory order (a/x.txt before a.txt) and sorts afterwards" }, () => {
      const root = tmpRepo({ "a.txt": "1", "a/x.txt": "2" });
      assert.deepEqual(listFiles(root), ["a.txt", "a/x.txt"]);
      assert.deepEqual(listFiles(root, 1), ["a.txt"]);
    });

  test("empty and missing roots give an empty list", () => {
    const root = tmpRepo();
    assert.deepEqual(listFiles(root), []);
    assert.deepEqual(listFiles(join(root, "does-not-exist")), []);
  });

  test("symlinks to files are listed, broken symlinks are skipped", () => {
    const root = tmpRepo({ "real.txt": "x" });
    symlinkSync(join(root, "real.txt"), join(root, "link.txt"));
    symlinkSync(join(root, "missing.txt"), join(root, "broken.txt"));
    assert.deepEqual(listFiles(root), ["link.txt", "real.txt"]);
  });

  test("a symlink to a directory is not followed, wherever it points", () => {
    const outside = tmpRepo({ "secret.txt": "s", "deep/more.txt": "m" });
    const root = tmpRepo({ "real/a.txt": "a", "top.txt": "t" });
    symlinkSync(join(root, "real"), join(root, "alias"));          // inside the repository
    symlinkSync(outside, join(root, "vendor"));                    // outside the repository
    symlinkSync(join(outside, "secret.txt"), join(root, "secret-link.txt"));   // a file link is still listed
    assert.deepEqual(listFiles(root), ["real/a.txt", "secret-link.txt", "top.txt"]);
  });

  test("a symlink loop does not multiply the files", () => {
    const root = tmpRepo({ "a/f.txt": "x" });
    symlinkSync("..", join(root, "a", "up"));                       // a/up -> the repository root
    symlinkSync(join(root, "a"), join(root, "a", "self"));
    assert.deepEqual(listFiles(root), ["a/f.txt"]);
  });

  test("an empty directory contributes nothing", () => {
    const root = tmpRepo({ "a.txt": "x" });
    mkdirSync(join(root, "empty"));
    assert.deepEqual(listFiles(root), ["a.txt"]);
  });
});

describe("listFiles (git repository)", () => {
  const repo = (files: Record<string, string>) => {
    const root = tmpRepo(files);
    git(root, "init", "-q");
    return root;
  };

  test("lists tracked and untracked files, honours .gitignore, sorted", { skip: NO_GIT }, () => {
    const root = repo({ ".gitignore": "*.log\nsecret/\n", "src/b.py": "b", "src/a.py": "a", "debug.log": "x", "secret/key.txt": "x", "README.md": "r" });
    git(root, "add", "src/a.py");
    assert.deepEqual(listFiles(root), [".gitignore", "README.md", "src/a.py", "src/b.py"]);
  });

  test("ignored directories are dropped even when git tracks them", { skip: NO_GIT }, () => {
    const root = repo({ "src/a.py": "a", "node_modules/p/i.js": "x", "dist/o.js": "x", "pkg/build/x.o": "x" });
    git(root, "add", "-A");
    assert.deepEqual(listFiles(root), ["src/a.py"]);
  });

  test("a tracked file deleted from disk is not listed", { skip: NO_GIT }, () => {
    const root = repo({ "a.txt": "a", "b.txt": "b" });
    git(root, "add", "-A");
    rmSync(join(root, "b.txt"));
    assert.deepEqual(listFiles(root), ["a.txt"]);
  });

  test("max caps the listing", { skip: NO_GIT }, () => {
    const root = repo({ "c.txt": "c", "a.txt": "a", "b.txt": "b" });
    assert.deepEqual(listFiles(root, 2), ["a.txt", "b.txt"]);
  });

  test("a repository without any file falls back to the walk and stays empty", { skip: NO_GIT }, () => {
    assert.deepEqual(listFiles(repo({})), []);
  });

  test("files with non-ASCII or spaced names are listed (git quotes such paths by default)", { skip: NO_GIT }, () => {
    const root = repo({ "příklad.py": "x", "a b.txt": "y", "src/žluťoučký kůň.md": "z" });
    git(root, "add", "příklad.py");
    assert.deepEqual(listFiles(root), ["a b.txt", "příklad.py", "src/žluťoučký kůň.md"]);
  });

  test("a regular FILE named like an ignored directory is kept, as in the walk", { skip: NO_GIT }, () => {
    const files = { "build": "#!/bin/sh\n", "env": "A=1\n", "scripts/out": "x", "src/a.py": "a" };
    const plain = listFiles(tmpRepo(files));
    assert.deepEqual(listFiles(repo(files)), plain);
    assert.deepEqual(plain, ["build", "env", "scripts/out", "src/a.py"]);
  });

  test("a nested git repository contributes its files, not a bare 'sub/' entry",
    { skip: NO_GIT, todo: "known limitation (test/README.md): git lists an untracked nested repository as the directory 'sub/', so its files are invisible to the pack and edits inside it go unnoticed" }, () => {
      const root = repo({ "top.txt": "t", "sub/inner.txt": "i" });
      git(join(root, "sub"), "init", "-q");
      assert.deepEqual(listFiles(root), ["sub/inner.txt", "top.txt"]);
    });

  test("git listing and walk agree on an ordinary tree", { skip: NO_GIT }, () => {
    const files = { "b.txt": "b", "a/z.txt": "z", "a.txt": "a", "Zeta.txt": "Z", "node_modules/x/y.js": "n", "t/test_a.py": "t" };
    assert.deepEqual(listFiles(repo(files)), listFiles(tmpRepo(files)));
  });
});

describe("isTextFile", () => {
  test("plain and UTF-8 text is text", () => {
    const root = tmpRepo({ "a.txt": "hello\nworld\n", "cz.txt": "Příliš žluťoučký kůň úpěl ďábelské ódy\n" });
    assert.equal(isTextFile(join(root, "a.txt")), true);
    assert.equal(isTextFile(join(root, "cz.txt")), true);
  });

  test("a NUL byte makes the file binary", () => {
    const root = tmpRepo({ "b.bin": Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x00, 0x01]), "c.bin": Buffer.concat([Buffer.from("text first"), Buffer.from([0])]) });
    assert.equal(isTextFile(join(root, "b.bin")), false);
    assert.equal(isTextFile(join(root, "c.bin")), false);
  });

  test("only the first 8 KiB are inspected", () => {
    const root = tmpRepo({
      "late.dat": Buffer.concat([Buffer.alloc(8192, 0x61), Buffer.from([0])]),
      "edge.dat": Buffer.concat([Buffer.alloc(8191, 0x61), Buffer.from([0])]),
    });
    assert.equal(isTextFile(join(root, "late.dat")), true);
    assert.equal(isTextFile(join(root, "edge.dat")), false);
  });

  test("empty file is text; missing file and directory are not", () => {
    const root = tmpRepo({ "empty.txt": "" });
    assert.equal(isTextFile(join(root, "empty.txt")), true);
    assert.equal(isTextFile(join(root, "missing.txt")), false);
    assert.equal(isTextFile(root), false);
  });
});

describe("fingerprint", () => {
  test("is a stable sha1 hex digest while nothing changes", () => {
    const root = tmpRepo({ "a.txt": "one", "src/b.txt": "two" });
    const files = listFiles(root);
    const fp = fingerprint(root, files);
    assert.match(fp, /^[0-9a-f]{40}$/);
    assert.equal(fingerprint(root, files), fp);
    assert.equal(fingerprint(root, listFiles(root)), fp);
  });

  test("changes when content of a different size is written", () => {
    const root = tmpRepo({ "a.txt": "one" });
    const before = fingerprint(root, ["a.txt"]);
    writeFileSync(join(root, "a.txt"), "one and more");
    assert.notEqual(fingerprint(root, ["a.txt"]), before);
  });

  test("changes when only the mtime moves (same size)", () => {
    const root = tmpRepo({ "a.txt": "one" });
    const before = fingerprint(root, ["a.txt"]);
    shiftMtime(join(root, "a.txt"), 5);
    const moved = fingerprint(root, ["a.txt"]);
    assert.notEqual(moved, before);
    assert.equal(fingerprint(root, ["a.txt"]), moved, "and is stable again afterwards");
  });

  test("changes when only the mode changes (chmod +x), with size and mtime untouched", () => {
    const root = tmpRepo({ "run.sh": "#!/bin/sh\nexit 0\n" });
    const file = join(root, "run.sh");
    const st = statSync(file);
    const before = fingerprint(root, ["run.sh"]);
    chmodSync(file, 0o755);
    utimesSync(file, st.atime, st.mtime);
    assert.notEqual(fingerprint(root, ["run.sh"]), before);
  });

  test("changes when a file is added or removed (through listFiles)", () => {
    const root = tmpRepo({ "a.txt": "one" });
    const fp1 = fingerprint(root, listFiles(root));
    write(root, "b.txt", "two");
    const fp2 = fingerprint(root, listFiles(root));
    assert.notEqual(fp2, fp1);
    rmSync(join(root, "b.txt"));
    assert.equal(fingerprint(root, listFiles(root)), fp1, "back to the original state");
    rmSync(join(root, "a.txt"));
    assert.notEqual(fingerprint(root, listFiles(root)), fp1);
  });

  test("changes when a listed file disappears from disk, and does not throw", () => {
    const root = tmpRepo({ "a.txt": "one", "b.txt": "two" });
    const before = fingerprint(root, ["a.txt", "b.txt"]);
    rmSync(join(root, "b.txt"));
    const gone = fingerprint(root, ["a.txt", "b.txt"]);
    assert.notEqual(gone, before);
    assert.notEqual(gone, fingerprint(root, ["a.txt"]));
  });

  test("a renamed file changes the fingerprint", () => {
    const root = tmpRepo({ "a.txt": "one" });
    const before = fingerprint(root, listFiles(root));
    rmSync(join(root, "a.txt"));
    write(root, "c.txt", "one");
    assert.notEqual(fingerprint(root, listFiles(root)), before);
  });

  test("files outside the list do not matter; an empty list has a fixed value", () => {
    const root = tmpRepo({ "a.txt": "one", "other.txt": "x" });
    const before = fingerprint(root, ["a.txt"]);
    writeFileSync(join(root, "other.txt"), "changed a lot");
    assert.equal(fingerprint(root, ["a.txt"]), before);
    assert.equal(fingerprint(root, []), fingerprint(tmpRepo(), []));
  });
});
