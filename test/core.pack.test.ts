// core.ts: mentionedFiles, buildPack, isProtected, systemNote
import assert from "node:assert/strict";
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import { after, describe, test } from "node:test";
import { buildPack, isProtected, listFiles, mentionedFiles, systemNote } from "../src/core.ts";
import { cleanup, tmpRepo } from "./helpers.ts";

after(cleanup);

const FENCE = "```";
const BIG = { packBytes: 60000, packFileBytes: 16000 };
const body = (n: number, ch = "x") => ch.repeat(n - 1) + "\n";   // exactly n bytes of text

describe("mentionedFiles", () => {
  const files = ["README.md", "src/app.py", "src/util/helpers.py", "tests/test_app.py", "pkg/a/index.ts", "pkg/b/index.ts", "Makefile"];
  const root = "/work/repo";

  test("absolute path under the root", () => {
    assert.deepEqual(mentionedFiles("Fix the bug in /work/repo/src/app.py please.", root, files), ["src/app.py"]);
    assert.deepEqual(mentionedFiles("See /work/repo/src/util/../app.py", root, files), ["src/app.py"], "dot segments are resolved");
    assert.deepEqual(mentionedFiles("Fix /work/repo/src/app.py", "/work/repo/", files), ["src/app.py"], "trailing slash on the root");
  });

  test("relative path, with ./ prefix or backslashes", () => {
    assert.deepEqual(mentionedFiles("Change src/util/helpers.py only.", root, files), ["src/util/helpers.py"]);
    assert.deepEqual(mentionedFiles("Change ./src/app.py only.", root, files), ["src/app.py"]);
    assert.deepEqual(mentionedFiles("Change src\\util\\helpers.py only.", root, files), ["src/util/helpers.py"]);
  });

  test("unique basename", () => {
    assert.deepEqual(mentionedFiles("The bug is in helpers.py.", root, files), ["src/util/helpers.py"]);
    assert.deepEqual(mentionedFiles("Update README.md", root, files), ["README.md"]);
  });

  test("ambiguous basename is ignored, but its full path still works", () => {
    assert.deepEqual(mentionedFiles("Something is off in index.ts.", root, files), []);
    assert.deepEqual(mentionedFiles("Something is off in pkg/b/index.ts.", root, files), ["pkg/b/index.ts"]);
  });

  test("paths outside the root are ignored", () => {
    assert.deepEqual(mentionedFiles("Compare with /etc/src/app.py and /work/repo2/src/app.py", root, files), []);
    assert.deepEqual(mentionedFiles("Compare with ../src/app.py and ../../README.md", root, files), []);
    assert.deepEqual(mentionedFiles("Go to /work/repo/../other/src/app.py", root, files), []);
    assert.deepEqual(mentionedFiles("See https://example.com/src/app.py for details", root, files), []);
  });

  test("surrounding punctuation, quotes and markdown do not get in the way", () => {
    for (const p of ["`src/app.py`", "(src/app.py)", "\"src/app.py\"", "'src/app.py'", "src/app.py.", "src/app.py,", "src/app.py:12", "**src/app.py**", "file:src/app.py", "<src/app.py>"]) {
      assert.deepEqual(mentionedFiles(`Look at ${p} now`, root, files), ["src/app.py"], `token ${p}`);
    }
  });

  test("result is unique and in order of first mention", () => {
    const prompt = "First tests/test_app.py, then src/app.py, then /work/repo/tests/test_app.py and again app.py and helpers.py.";
    assert.deepEqual(mentionedFiles(prompt, root, files), ["tests/test_app.py", "src/app.py", "src/util/helpers.py"]);
  });

  test("files that do not exist in the list are ignored; no mention → empty", () => {
    assert.deepEqual(mentionedFiles("Create src/new_module.py and missing.py", root, files), []);
    assert.deepEqual(mentionedFiles("Make it faster. Version 1.2.3, e.g. twice as fast.", root, files), []);
    assert.deepEqual(mentionedFiles("", root, files), []);
    assert.deepEqual(mentionedFiles("Fix src/app.py", root, []), []);
  });

  test("a relative path is matched exactly, not as a suffix of some other path", () => {
    assert.deepEqual(mentionedFiles("Edit util/helpers.py", root, ["src/util/helpers.py", "util/helpers.py"]), ["util/helpers.py"]);
  });

  test("a bare word equal to a unique extensionless basename (Makefile, Dockerfile)", () => {
    const repo = [...files, "docker/Dockerfile", "LICENSE"];
    assert.deepEqual(mentionedFiles("Fix the test target in the Makefile.", root, repo), ["Makefile"]);
    assert.deepEqual(mentionedFiles("The Dockerfile and `Makefile` need the new flag (see LICENSE).", root, repo), ["docker/Dockerfile", "Makefile", "LICENSE"]);
    assert.deepEqual(mentionedFiles("Makefile, Makefile and again Makefile", root, repo), ["Makefile"]);
  });

  test("bare words: exact case, unique basename, files only", () => {
    const repo = ["Makefile", "a/Dockerfile", "b/Dockerfile", "src/app.py", "bin/run"];
    assert.deepEqual(mentionedFiles("update the makefile and MAKEFILE", root, repo), [], "matching is case-sensitive");
    assert.deepEqual(mentionedFiles("update the Dockerfile", root, repo), [], "ambiguous basename");
    assert.deepEqual(mentionedFiles("look into src and bin", root, repo), [], "directories are not files");
    assert.deepEqual(mentionedFiles("Makefiles are fun; my-Makefile-notes", root, repo), [], "only the whole word counts");
    assert.deepEqual(mentionedFiles("fix a/Dockerfile", root, repo), ["a/Dockerfile"], "the path disambiguates");
  });

  test("extensionless relative paths with a slash (bin/run)", () => {
    const repo = ["bin/run", "scripts/ci/deploy", "src/app.py", "Makefile"];
    assert.deepEqual(mentionedFiles("The launcher bin/run is broken.", root, repo), ["bin/run"]);
    assert.deepEqual(mentionedFiles("Fix ./bin/run and `scripts/ci/deploy`, then src/app.py.", root, repo), ["bin/run", "scripts/ci/deploy", "src/app.py"]);
    assert.deepEqual(mentionedFiles("Fix bin\\run", root, repo), ["bin/run"]);
    assert.deepEqual(mentionedFiles("Fix /work/repo/bin/run", root, repo), ["bin/run"], "absolute, no extension");
    assert.deepEqual(mentionedFiles("input/output and/or ci/deploy", root, repo), [], "a path is matched whole, not by its tail");
    assert.deepEqual(mentionedFiles("see /usr/bin/run and ../bin/run", root, repo), [], "outside the root");
  });

  test("a unique extensionless basename is found as a bare word (run → bin/run)", () => {
    assert.deepEqual(mentionedFiles("The run script fails.", root, ["bin/run", "src/app.py"]), ["bin/run"]);
  });
});

describe("buildPack", () => {
  test("everything fits → mode 'all' with the tree and every file", () => {
    const root = tmpRepo({ "README.md": "# Demo\n", "src/app.py": "def f():\n    return 1\n", "tests/test_app.py": "import app\n" });
    const files = listFiles(root);
    const pack = buildPack(root, "Fix f.", files, BIG);
    assert.equal(pack.mode, "all");
    assert.equal(pack.skipped, 0);
    assert.deepEqual([...pack.included].sort(), files);
    assert.ok(pack.text.startsWith(`### File tree (3 files)\n${FENCE}\nREADME.md\nsrc/app.py\ntests/test_app.py\n${FENCE}`), pack.text);
    assert.ok(pack.text.includes(`### src/app.py\n${FENCE}\ndef f():\n    return 1\n${FENCE}`));
    assert.ok(pack.text.includes(`### README.md\n${FENCE}\n# Demo\n${FENCE}`));
    assert.ok(pack.text.includes(`### tests/test_app.py\n${FENCE}\nimport app\n${FENCE}`));
  });

  test("order: files named in the prompt, then tests, then the rest (smallest first)", () => {
    const root = tmpRepo({
      "zz_named.py": body(40), "tests/test_b.py": body(30), "a_test.go": body(30), "web/x.spec.js": body(30), "web/y.test.ts": body(30),
      "test_root.py": body(30), "__tests__/k.js": body(30), "spec/s.rb": body(30),
      "big.py": body(300), "small.py": body(10), "mid.py": body(100), "also_mid.py": body(100),
    });
    const pack = buildPack(root, "Please change zz_named.py.", listFiles(root), BIG);
    assert.equal(pack.mode, "all");
    assert.deepEqual(pack.included, [
      "zz_named.py",
      "__tests__/k.js", "a_test.go", "spec/s.rb", "test_root.py", "tests/test_b.py", "web/x.spec.js", "web/y.test.ts",
      "small.py", "also_mid.py", "mid.py", "big.py",
    ]);
    const positions = pack.included.map((f) => pack.text.indexOf(`### ${f}\n`));
    assert.deepEqual([...positions].sort((a, b) => a - b), positions, "sections appear in the same order");
    assert.ok(positions.every((p) => p > 0));
  });

  test("empty files do not prevent 'all', are listed in the tree but carry no section", () => {
    const root = tmpRepo({ "pkg/__init__.py": "", "pkg/mod.py": "x = 1\n", "tests/__init__.py": "" });
    const pack = buildPack(root, "", listFiles(root), BIG);
    assert.equal(pack.mode, "all");
    assert.deepEqual(pack.included, ["pkg/mod.py"]);
    assert.equal(pack.skipped, 0);
    assert.ok(pack.text.includes("### File tree (3 files)"));
    assert.ok(pack.text.includes("pkg/__init__.py\n"));
    assert.ok(!pack.text.includes("### pkg/__init__.py"));
  });

  test("budget exceeded → 'partial': prompt-named files first, then tests, then what still fits", () => {
    const root = tmpRepo({
      "src/named.py": body(300), "tests/test_a.py": body(200), "a_small.py": body(50), "b_large.py": body(400), "c_medium.py": body(100),
    });
    const files = listFiles(root);
    const pack = buildPack(root, "The bug is in src/named.py.", files, { packBytes: 600, packFileBytes: 16000 });
    assert.equal(pack.mode, "partial");
    assert.deepEqual(pack.included, ["src/named.py", "tests/test_a.py", "a_small.py"]);
    assert.equal(pack.skipped, 2);
    assert.ok(pack.text.includes("### File tree (5 files)"), "the tree still lists everything");
    assert.ok(pack.text.includes("b_large.py\n"));
    assert.ok(!pack.text.includes("### b_large.py"));
    assert.ok(!pack.text.includes("### c_medium.py"));
  });

  test("without the prompt naming it, the same file loses its place to tests and small files", () => {
    const root = tmpRepo({ "src/named.py": body(300), "tests/test_a.py": body(200), "a_small.py": body(50), "c_medium.py": body(100) });
    const pack = buildPack(root, "Fix the bug.", listFiles(root), { packBytes: 400, packFileBytes: 16000 });
    assert.deepEqual(pack.included, ["tests/test_a.py", "a_small.py", "c_medium.py"]);
    assert.equal(pack.mode, "partial");
    assert.equal(pack.skipped, 1);
  });

  test("a file that does not fit is skipped, smaller ones after it are still taken; the budget is inclusive", () => {
    const root = tmpRepo({ "named_big.py": body(500), "tests/test_a.py": body(100), "z.py": body(100) });
    const files = listFiles(root);
    const tight = buildPack(root, "See named_big.py", files, { packBytes: 200, packFileBytes: 16000 });
    assert.deepEqual(tight.included, ["tests/test_a.py", "z.py"]);
    assert.equal(tight.mode, "partial");
    const exact = buildPack(root, "See named_big.py", files, { packBytes: 700, packFileBytes: 16000 });
    assert.equal(exact.mode, "all", "500 + 100 + 100 bytes fit a 700 byte budget exactly");
    assert.equal(buildPack(root, "See named_big.py", files, { packBytes: 699, packFileBytes: 16000 }).mode, "partial");
  });

  test("oversized files are skipped (limit inclusive) and make the pack partial", () => {
    const root = tmpRepo({ "small.py": body(20), "exact.py": body(100), "huge.py": body(101) });
    const pack = buildPack(root, "Fix huge.py", listFiles(root), { packBytes: 60000, packFileBytes: 100 });
    assert.deepEqual(pack.included, ["small.py", "exact.py"]);
    assert.equal(pack.mode, "partial");
    assert.equal(pack.skipped, 1);
    assert.ok(pack.text.includes("huge.py\n"), "still in the tree");
    assert.ok(!pack.text.includes("### huge.py"));
  });

  test("binary files are skipped and make the pack partial", () => {
    const root = tmpRepo({ "a.py": "x = 1\n", "logo.png": Buffer.from([0x89, 0x50, 0x4e, 0x47, 0, 0, 0, 13]) });
    const pack = buildPack(root, "Use logo.png", listFiles(root), BIG);
    assert.deepEqual(pack.included, ["a.py"]);
    assert.equal(pack.mode, "partial");
    assert.equal(pack.skipped, 1);
    assert.ok(!pack.text.includes("### logo.png"));
  });

  test("a file containing ``` is wrapped in a longer fence", () => {
    const md = `# Doc\n\n${FENCE}python\nprint(1)\n${FENCE}\n`;
    const root = tmpRepo({ "doc.md": md, "plain.txt": "no fences here\n" });
    const pack = buildPack(root, "", listFiles(root), BIG);
    assert.ok(pack.text.includes(`### doc.md\n\`\`\`\`\n${md}\`\`\`\``), pack.text);
    assert.ok(pack.text.includes(`### plain.txt\n${FENCE}\nno fences here\n${FENCE}`));
  });

  test("the fence is always longer than any backtick run inside the file", () => {
    const md = "# Nested\n\n````markdown\n```js\nlet a = 1;\n```\n````\n\nand `````five`````\n";
    const root = tmpRepo({ "nested.md": md });
    const pack = buildPack(root, "", ["nested.md"], BIG);
    const m = /### nested\.md\n(`+)\n/.exec(pack.text);
    assert.ok(m, "section header with a fence");
    const fence = m[1];
    assert.ok(fence.length > 5, `fence of ${fence.length} backticks cannot enclose a run of 5`);
    assert.ok(pack.text.endsWith(`${fence}\n${md}${fence}`));
  });

  test("a body without a trailing newline gets one before the closing fence", () => {
    const root = tmpRepo({ "a.txt": "no newline at end" });
    const pack = buildPack(root, "", ["a.txt"], BIG);
    assert.ok(pack.text.endsWith(`### a.txt\n${FENCE}\nno newline at end\n${FENCE}`));
  });

  test("nothing eligible → mode 'none' with empty text", () => {
    const root = tmpRepo({ "empty.py": "", "blob.bin": Buffer.from([0, 1, 2, 3]), "huge.txt": body(500) });
    const files = listFiles(root);
    const pack = buildPack(root, "Fix huge.txt", files, { packBytes: 60000, packFileBytes: 100 });
    assert.equal(pack.mode, "none");
    assert.equal(pack.text, "");
    assert.deepEqual(pack.included, []);
    assert.deepEqual(buildPack(root, "", [], BIG), { text: "", included: [], mode: "none", skipped: 0 });
    assert.equal(buildPack(tmpRepo({ "a.py": body(50) }), "", ["a.py"], { packBytes: 10, packFileBytes: 16000 }).mode, "none", "budget smaller than every file");
  });

  test("listed paths that are missing or are directories are not packed and make it partial", () => {
    const root = tmpRepo({ "a.py": "x = 1\n" });
    mkdirSync(join(root, "sub"));
    const pack = buildPack(root, "", ["a.py", "gone.py", "sub"], BIG);
    assert.deepEqual(pack.included, ["a.py"]);
    assert.equal(pack.mode, "partial");
    assert.equal(pack.skipped, 2);
  });

  test("the tree is cut after 400 entries", () => {
    const root = tmpRepo({ "real.py": "x = 1\n" });
    const files = [...Array.from({ length: 450 }, (_, i) => `ghost/f${String(i).padStart(3, "0")}.py`), "real.py"];
    const pack = buildPack(root, "", files, BIG);
    assert.ok(pack.text.startsWith(`### File tree (451 files)\n${FENCE}\nghost/f000.py\n`));
    assert.ok(pack.text.includes("ghost/f399.py\n… (51 more)\n"));
    assert.ok(!pack.text.includes("ghost/f400.py"));
    assert.equal(pack.mode, "partial");
    const exactly400 = buildPack(root, "", [...files.slice(0, 399), "real.py"], BIG);
    assert.ok(!exactly400.text.includes("more)"));
  });

  test("the prompt can name a file by absolute path or unique basename", () => {
    const root = tmpRepo({ "deep/dir/target.py": body(200), "a.py": body(50), "b.py": body(50), "c.py": body(50), "d.py": body(50) });
    const files = listFiles(root);
    const budget = { packBytes: 250, packFileBytes: 16000 };
    assert.deepEqual(buildPack(root, `Fix ${join(root, "deep/dir/target.py")}`, files, budget).included, ["deep/dir/target.py", "a.py"]);
    assert.deepEqual(buildPack(root, "Fix target.py", files, budget).included, ["deep/dir/target.py", "a.py"]);
    assert.deepEqual(buildPack(root, "Fix it", files, budget).included, ["a.py", "b.py", "c.py", "d.py"]);
  });

  test("the prompt can name an extensionless file (Makefile) to move it to the front", () => {
    const root = tmpRepo({ "Makefile": body(200), "a.py": body(50), "b.py": body(50), "c.py": body(50), "d.py": body(50) });
    const files = listFiles(root);
    const budget = { packBytes: 250, packFileBytes: 16000 };
    assert.deepEqual(buildPack(root, "Add a lint target to the Makefile.", files, budget).included, ["Makefile", "a.py"]);
    assert.deepEqual(buildPack(root, "Add a lint target.", files, budget).included, ["a.py", "b.py", "c.py", "d.py"]);
  });

  test("is deterministic", () => {
    const root = tmpRepo({ "b.py": body(30), "a.py": body(30), "tests/test_a.py": body(30), "c/d.py": body(5) });
    const files = listFiles(root);
    assert.deepEqual(buildPack(root, "x", files, BIG), buildPack(root, "x", [...files], BIG));
  });
});

describe("isProtected", () => {
  const root = "/work/repo";

  test("nothing protected or no path → false", () => {
    assert.equal(isProtected("tests/test_a.py", root, []), false);
    assert.equal(isProtected("", root, ["tests/"]), false);
  });

  test("directory fragment 'tests/': relative paths", () => {
    const p = ["tests/"];
    assert.equal(isProtected("tests/test_a.py", root, p), true);
    assert.equal(isProtected("./tests/test_a.py", root, p), true);
    assert.equal(isProtected("tests/unit/deep/test_a.py", root, p), true);
    assert.equal(isProtected("pkg/tests/test_a.py", root, p), true, "nested tests/ directory");
    assert.equal(isProtected("src/app.py", root, p), false);
    assert.equal(isProtected("mytests/test_a.py", root, p), false);
    assert.equal(isProtected("src/mytests/test_a.py", root, p), false);
    assert.equal(isProtected("tests.py", root, p), false);
    assert.equal(isProtected("src/tests.py", root, p), false);
    assert.equal(isProtected("test_tests.py", root, p), false);
  });

  test("directory fragment 'tests/': absolute paths", () => {
    const p = ["tests/"];
    assert.equal(isProtected("/work/repo/tests/test_a.py", root, p), true);
    assert.equal(isProtected("/work/repo/pkg/tests/test_a.py", root, p), true);
    assert.equal(isProtected("/work/repo/src/app.py", root, p), false);
    assert.equal(isProtected("/work/repo/src/../tests/test_a.py", root, p), true, "dot segments are resolved");
    assert.equal(isProtected("/work/repo/tests/../src/app.py", root, p), false, "resolves to src/app.py");
    assert.equal(isProtected("/work/repo/tests/test_a.py", "/work/repo/", p), true, "trailing slash on the root");
  });

  test("an absolute root named like the fragment does not protect everything", () => {
    assert.equal(isProtected("/srv/tests/src/app.py", "/srv/tests", ["tests/"]), false);
    assert.equal(isProtected("/srv/tests/tests/test_a.py", "/srv/tests", ["tests/"]), true);
  });

  test("file fragment", () => {
    const p = ["config.yml"];
    assert.equal(isProtected("config.yml", root, p), true);
    assert.equal(isProtected("./config.yml", root, p), true);
    assert.equal(isProtected("deploy/config.yml", root, p), true);
    assert.equal(isProtected("/work/repo/config.yml", root, p), true);
    assert.equal(isProtected("/work/repo/deploy/config.yml", root, p), true);
    assert.equal(isProtected("myconfig.yml", root, p), false);
    assert.equal(isProtected("config.yml.bak", root, p), false);
    assert.equal(isProtected("config.yaml", root, p), false);
    assert.equal(isProtected("/work/repo/src/app.py", root, p), false);
  });

  test("file fragment with a directory part", () => {
    const p = ["tests/test_app.py"];
    assert.equal(isProtected("tests/test_app.py", root, p), true);
    assert.equal(isProtected("/work/repo/tests/test_app.py", root, p), true);
    assert.equal(isProtected("tests/test_other.py", root, p), false);
    assert.equal(isProtected("mytests/test_app.py", root, p), false);
  });

  test("a fragment without a trailing slash also covers a directory of that name", () => {
    assert.equal(isProtected("fixtures/data.json", root, ["fixtures"]), true);
    assert.equal(isProtected("/work/repo/fixtures/data.json", root, ["fixtures"]), true);
    assert.equal(isProtected("fixtures2/data.json", root, ["fixtures"]), false);
  });

  test("'./' in front of a fragment is ignored", () => {
    assert.equal(isProtected("tests/test_a.py", root, ["./tests/"]), true);
    assert.equal(isProtected("config.yml", root, ["./config.yml"]), true);
  });

  test("several fragments: any match protects", () => {
    const p = ["tests/", "config.yml", "docs/spec.md"];
    assert.equal(isProtected("docs/spec.md", root, p), true);
    assert.equal(isProtected("config.yml", root, p), true);
    assert.equal(isProtected("tests/x.py", root, p), true);
    assert.equal(isProtected("docs/other.md", root, p), false);
  });

  test("a relative path with dot segments is judged by where it points", () => {
    const p = ["tests/"];
    assert.equal(isProtected("src/../tests/test_a.py", root, p), true);
    assert.equal(isProtected("tests/../src/app.py", root, p), false);
    assert.equal(isProtected("tests/unit/../../src/app.py", root, p), false);
    assert.equal(isProtected("./src/./../tests//test_a.py", root, p), true);
    assert.equal(isProtected("tests/./unit/../test_a.py", root, p), true);
    assert.equal(isProtected("src/../config.yml", root, ["config.yml"]), true);
    assert.equal(isProtected("config.yml/../other.yml", root, ["config.yml"]), false);
  });

  test("letter case does not matter, in the path or in the fragment", () => {
    assert.equal(isProtected("Tests/test_a.py", root, ["tests/"]), true);
    assert.equal(isProtected("TESTS/Unit/Test_A.py", root, ["tests/"]), true);
    assert.equal(isProtected("tests/test_a.py", root, ["Tests/"]), true);
    assert.equal(isProtected("/work/repo/TESTS/test_a.py", root, ["tests/"]), true);
    assert.equal(isProtected("/WORK/REPO/tests/test_a.py", root, ["tests/"]), true);
    assert.equal(isProtected("Config.YML", root, ["config.yml"]), true);
    assert.equal(isProtected("deploy/CONFIG.yml", root, ["Config.yml"]), true);
    assert.equal(isProtected("Src/App.py", root, ["tests/", "config.yml"]), false);
  });
});

describe("systemNote", () => {
  const WHOLE = "attached the whole repository";
  const PARTIAL = "attached the most relevant files";
  const RUNS = "runs the check command itself";
  const NO_CHECK = "No check command is known yet";

  test("always: leading blank line, heading, one-turn advice, trailing newline", () => {
    for (const hasPack of [true, false]) for (const packAll of [true, false]) for (const hasCheck of [true, false]) {
      const note = systemNote({ hasPack, packAll, hasCheck });
      assert.ok(note.startsWith("\n## Autocheck"), "starts on a new line so it can be appended to a system prompt");
      assert.ok(note.endsWith("\n"));
      assert.ok(note.includes("Send independent edits in ONE turn"));
      assert.equal(note.split("\n").filter((l) => l.startsWith("- ")).length, (hasPack ? 1 : 0) + (hasCheck ? 2 : 1) + 1);
    }
  });

  test("whole-repository pack with a check", () => {
    const note = systemNote({ hasPack: true, packAll: true, hasCheck: true });
    assert.ok(note.includes(WHOLE) && !note.includes(PARTIAL));
    assert.ok(note.includes("do not list directories"));
    assert.ok(note.includes(RUNS) && note.includes("PASSED"));
    assert.ok(!note.includes(NO_CHECK) && !note.includes("set_check"));
  });

  test("partial pack with a check", () => {
    const note = systemNote({ hasPack: true, packAll: false, hasCheck: true });
    assert.ok(note.includes(PARTIAL) && !note.includes(WHOLE));
    assert.ok(note.includes(RUNS));
  });

  test("no pack: no pack line, whatever packAll says", () => {
    for (const packAll of [true, false]) {
      const note = systemNote({ hasPack: false, packAll, hasCheck: true });
      assert.ok(!note.includes("Context pack") && !note.includes(WHOLE) && !note.includes(PARTIAL));
      assert.ok(note.includes(RUNS));
    }
  });

  test("pack-only mode (loop off): the pack line and the one-turn advice, nothing about checks", () => {
    for (const hasCheck of [true, false]) {
      const whole = systemNote({ hasPack: true, packAll: true, hasCheck, loop: false });
      assert.ok(whole.startsWith("\n## Autocheck") && whole.endsWith("\n"));
      assert.ok(whole.includes(WHOLE) && whole.includes("Send independent edits in ONE turn"));
      assert.ok(!whole.includes(RUNS) && !whole.includes(NO_CHECK) && !whole.includes("set_check") && !whole.includes("PASSED"));
      assert.equal(whole.split("\n").filter((l) => l.startsWith("- ")).length, 2);
      const partial = systemNote({ hasPack: true, packAll: false, hasCheck, loop: false });
      assert.ok(partial.includes(PARTIAL) && !partial.includes(WHOLE) && !partial.includes("set_check"));
      assert.equal(partial.split("\n").filter((l) => l.startsWith("- ")).length, 2);
    }
  });

  test("pack-only mode without a pack: no note at all", () => {
    assert.equal(systemNote({ hasPack: false, packAll: false, hasCheck: false, loop: false }), "");
    assert.equal(systemNote({ hasPack: false, packAll: true, hasCheck: true, loop: false }), "");
  });

  test("loop: true and loop omitted are the same", () => {
    for (const hasPack of [true, false]) for (const hasCheck of [true, false]) {
      assert.equal(systemNote({ hasPack, packAll: hasPack, hasCheck, loop: true }), systemNote({ hasPack, packAll: hasPack, hasCheck }));
    }
  });

  test("no check: the model is told to call set_check", () => {
    const withPack = systemNote({ hasPack: true, packAll: true, hasCheck: false });
    assert.ok(withPack.includes(NO_CHECK) && withPack.includes("`set_check`") && withPack.includes(WHOLE));
    assert.ok(!withPack.includes(RUNS));
    const bare = systemNote({ hasPack: false, packAll: false, hasCheck: false });
    assert.ok(bare.includes(NO_CHECK) && !bare.includes("Context pack"));
  });
});
