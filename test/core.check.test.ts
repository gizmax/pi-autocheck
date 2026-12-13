// core.ts: detectCheck, checkFromPrompt, filterOutput, runCheck
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { after, describe, test } from "node:test";
import { checkFromPrompt, detectCheck, filterOutput, runCheck } from "../src/core.ts";
import { cleanup, hasCommand, tmpRepo } from "./helpers.ts";

after(cleanup);

const NO_PYTHON = hasCommand("python3") ? false : "python3 is not available";
const FENCE = "```";
const block = (body: string, lang = "bash") => `${FENCE}${lang}\n${body}\n${FENCE}`;
const RUN = { timeoutMs: 10000, tailLines: 25, tailChars: 2500 };

describe("detectCheck", () => {
  const PYTEST = "python3 -m pytest -q";

  test("pytest markers: pytest.ini, conftest.py, pyproject [tool.pytest…], setup.cfg [tool:pytest]", () => {
    assert.equal(detectCheck(tmpRepo({ "pytest.ini": "[pytest]\n" })), PYTEST);
    assert.equal(detectCheck(tmpRepo({ "conftest.py": "" })), PYTEST);
    assert.equal(detectCheck(tmpRepo({ "pyproject.toml": "[project]\nname='x'\n\n[tool.pytest.ini_options]\naddopts='-q'\n" })), PYTEST);
    assert.equal(detectCheck(tmpRepo({ "setup.cfg": "[metadata]\nname=x\n\n[tool:pytest]\naddopts=-q\n" })), PYTEST);
  });

  test("pyproject.toml / setup.cfg without a pytest section are not pytest markers", () => {
    assert.equal(detectCheck(tmpRepo({ "pyproject.toml": "[project]\nname='x'\n[tool.black]\nline-length=100\n" })), "");
    assert.equal(detectCheck(tmpRepo({ "setup.cfg": "[metadata]\nname=x\n" })), "");
  });

  test("tests/ or test/ directory with unittest files", () => {
    assert.equal(detectCheck(tmpRepo({ "tests/test_app.py": "x", "app.py": "x" })), "python3 -m unittest discover -s tests -q");
    assert.equal(detectCheck(tmpRepo({ "test/test_app.py": "x", "app.py": "x" })), "python3 -m unittest discover -s test -q");
    assert.equal(detectCheck(tmpRepo({ "tests/test_app.py": "x", "tests/unit/test_deep.py": "x" })), "python3 -m unittest discover -s tests -q", "one discoverable file is enough");
  });

  test("tests in sub-directories count only when every directory below tests/ is a package", () => {
    const U = "python3 -m unittest discover -s tests -q";
    assert.equal(detectCheck(tmpRepo({ "tests/unit/test_deep.py": "x", "tests/unit/__init__.py": "" })), U);
    assert.equal(detectCheck(tmpRepo({ "tests/a/b/test_deep.py": "x", "tests/a/__init__.py": "", "tests/a/b/__init__.py": "" })), U);
    assert.equal(detectCheck(tmpRepo({ "tests/unit/test_deep.py": "x" })), "", "tests/unit is not a package");
    assert.equal(detectCheck(tmpRepo({ "tests/unit/test_deep.py": "x", "tests/__init__.py": "" })), "", "__init__.py in tests/ itself does not help");
    assert.equal(detectCheck(tmpRepo({ "tests/a/b/test_deep.py": "x", "tests/a/b/__init__.py": "" })), "", "tests/a is not a package");
    assert.equal(detectCheck(tmpRepo({ "tests/a/b/test_deep.py": "x", "tests/a/__init__.py": "" })), "", "tests/a/b is not a package");
    assert.equal(detectCheck(tmpRepo(), ["tests/unit/test_deep.py", "tests/unit/__init__.py"]), U, "judged from the file list");
  });

  test("undiscoverable tests fall through to the remaining rules", () => {
    const deep = { "tests/unit/test_deep.py": "x" };
    assert.equal(detectCheck(tmpRepo({ ...deep, "test/test_ok.py": "x" })), "python3 -m unittest discover -s test -q");
    assert.equal(detectCheck(tmpRepo({ ...deep, "test_root.py": "x" })), "python3 -m unittest discover -q");
    assert.equal(detectCheck(tmpRepo({ ...deep, "package.json": JSON.stringify({ scripts: { test: "node --test" } }) })), "npm test --silent");
    assert.equal(detectCheck(tmpRepo({ ...deep, "Makefile": "test:\n\ttrue\n" })), "make test");
    assert.equal(detectCheck(tmpRepo({ ...deep, "pytest.ini": "" })), "python3 -m pytest -q", "pytest finds them, and comes first anyway");
  });

  test("tests/ wins over test/ when both hold tests", () => {
    assert.equal(detectCheck(tmpRepo({ "tests/test_a.py": "x", "test/test_b.py": "x" })), "python3 -m unittest discover -s tests -q");
  });

  test("a tests/ directory without test*.py files is not a unittest marker", () => {
    assert.equal(detectCheck(tmpRepo({ "tests/helper.py": "x", "tests/data.json": "{}", "tests/README.md": "x" })), "");
    assert.equal(detectCheck(tmpRepo({ "mytests/test_a.py": "x" })), "", "only top-level tests/ or test/ count");
  });

  test("root-level test_*.py", () => {
    assert.equal(detectCheck(tmpRepo({ "test_app.py": "x", "app.py": "x" })), "python3 -m unittest discover -q");
  });

  test("root-level *_test.py: the detected command really runs those tests", { skip: NO_PYTHON }, () => {
    const passing = "import unittest\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertEqual(1 + 1, 2)\n";
    const failing = "import unittest\n\nclass T(unittest.TestCase):\n    def test_bad(self):\n        self.assertEqual(1 + 1, 3)\n";
    const good = tmpRepo({ "app_test.py": passing });
    const cmd = detectCheck(good);
    assert.match(cmd, /^python3 -m unittest discover\b/);
    const ok = runCheck(cmd, good, RUN);
    assert.equal(ok.ok, true, `"${cmd}" must pass on a passing *_test.py; got exit ${ok.code}: ${ok.tail}`);
    assert.match(ok.tail, /Ran 1 test/);
    const bad = tmpRepo({ "app_test.py": failing });
    const ko = runCheck(detectCheck(bad), bad, RUN);
    assert.equal(ko.ok, false);
    assert.match(ko.tail, /FAILED \(failures=1\)/);
  });

  test("the unittest command detected for a package sub-directory really runs its tests", { skip: NO_PYTHON }, () => {
    const code = "import unittest\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n";
    const root = tmpRepo({ "tests/unit/test_deep.py": code, "tests/unit/__init__.py": "" });
    const r = runCheck(detectCheck(root), root, RUN);
    assert.equal(r.ok, true, `exit ${r.code}: ${r.tail}`);
    assert.match(r.tail, /Ran 1 test/);
    const bare = tmpRepo({ "tests/unit/test_deep.py": code });
    const none = runCheck("python3 -m unittest discover -s tests -q", bare, RUN);
    assert.match(none.tail, /Ran 0 tests/, "the reason for the rule: without the package marker discovery finds nothing");
  });

  test("root-level test_*.py command is unchanged when *_test.py files exist next to it", () => {
    assert.equal(detectCheck(tmpRepo({ "test_a.py": "x", "b_test.py": "x" })), "python3 -m unittest discover -q");
  });

  test("python files that are not tests do not trigger detection", () => {
    assert.equal(detectCheck(tmpRepo({ "app.py": "x", "testing.py": "x", "src/test_nested.py": "x", "latest.py": "x" })), "");
  });

  test("package.json with a real test script → npm", () => {
    assert.equal(detectCheck(tmpRepo({ "package.json": JSON.stringify({ scripts: { test: "node --test" } }) })), "npm test --silent");
  });

  test("package.json: npm-init placeholder, missing/empty script and invalid JSON are not checks", () => {
    const placeholder = 'echo "Error: no test specified" && exit 1';
    assert.equal(detectCheck(tmpRepo({ "package.json": JSON.stringify({ scripts: { test: placeholder } }) })), "");
    assert.equal(detectCheck(tmpRepo({ "package.json": JSON.stringify({ name: "x" }) })), "");
    assert.equal(detectCheck(tmpRepo({ "package.json": JSON.stringify({ scripts: { build: "tsc" } }) })), "");
    assert.equal(detectCheck(tmpRepo({ "package.json": JSON.stringify({ scripts: { test: "   " } }) })), "");
    assert.equal(detectCheck(tmpRepo({ "package.json": JSON.stringify({ scripts: { test: 42 } }) })), "");
    assert.equal(detectCheck(tmpRepo({ "package.json": "{ not json" })), "");
    assert.equal(detectCheck(tmpRepo({ "package.json": "null" })), "");
  });

  test("package.json: the lockfile picks the runner", () => {
    const pkg = { "package.json": JSON.stringify({ scripts: { test: "vitest run" } }) };
    assert.equal(detectCheck(tmpRepo({ ...pkg, "package-lock.json": "{}" })), "npm test --silent");
    assert.equal(detectCheck(tmpRepo({ ...pkg, "pnpm-lock.yaml": "" })), "pnpm test");
    assert.equal(detectCheck(tmpRepo({ ...pkg, "yarn.lock": "" })), "yarn test");
    assert.equal(detectCheck(tmpRepo({ ...pkg, "bun.lockb": "" })), "bun run test", "the script, not bun's own test runner");
    assert.equal(detectCheck(tmpRepo({ ...pkg, "bun.lock": "" })), "bun run test");
    assert.equal(detectCheck(tmpRepo({ ...pkg, "pnpm-lock.yaml": "", "yarn.lock": "", "bun.lock": "" })), "pnpm test", "pnpm > yarn > bun");
    assert.equal(detectCheck(tmpRepo({ ...pkg, "yarn.lock": "", "bun.lock": "" })), "yarn test");
  });

  test("a lockfile without a test script detects nothing", () => {
    assert.equal(detectCheck(tmpRepo({ "package.json": JSON.stringify({ name: "x" }), "pnpm-lock.yaml": "" })), "");
    assert.equal(detectCheck(tmpRepo({ "yarn.lock": "" })), "");
  });

  test("Cargo.toml, go.mod, Makefile test target", () => {
    assert.equal(detectCheck(tmpRepo({ "Cargo.toml": "[package]\nname='x'\n" })), "cargo test -q");
    assert.equal(detectCheck(tmpRepo({ "go.mod": "module x\n" })), "go test ./...");
    assert.equal(detectCheck(tmpRepo({ "Makefile": "all: build\n\nbuild:\n\tcc x.c\n\ntest: build\n\t./run-tests\n" })), "make test");
    assert.equal(detectCheck(tmpRepo({ "Makefile": "test:\n\ttrue\n" })), "make test");
  });

  test("a Makefile without a test target detects nothing", () => {
    assert.equal(detectCheck(tmpRepo({ "Makefile": "all:\n\ttrue\n" })), "");
    assert.equal(detectCheck(tmpRepo({ "Makefile": ".PHONY: test-all\ntests:\n\ttrue\ntest-all:\n\ttrue\n" })), "");
    assert.equal(detectCheck(tmpRepo({ "Makefile": "run:\n\t@echo test: not a target\n" })), "");
  });

  test("nothing recognisable → empty string", () => {
    assert.equal(detectCheck(tmpRepo()), "");
    assert.equal(detectCheck(tmpRepo({ "README.md": "# x\n", "src/main.c": "int main(){}\n" })), "");
  });

  test("priority: pytest > unittest > package.json > Cargo > go > Makefile", () => {
    const pkg = JSON.stringify({ scripts: { test: "node --test" } });
    const all = { "pytest.ini": "", "tests/test_a.py": "x", "package.json": pkg, "Cargo.toml": "", "go.mod": "", "Makefile": "test:\n\ttrue\n" };
    const drop = (...keys: string[]) => Object.fromEntries(Object.entries(all).filter(([k]) => !keys.includes(k)));
    assert.equal(detectCheck(tmpRepo(all)), PYTEST);
    assert.equal(detectCheck(tmpRepo(drop("pytest.ini"))), "python3 -m unittest discover -s tests -q");
    assert.equal(detectCheck(tmpRepo(drop("pytest.ini", "tests/test_a.py"))), "npm test --silent");
    assert.equal(detectCheck(tmpRepo(drop("pytest.ini", "tests/test_a.py", "package.json"))), "cargo test -q");
    assert.equal(detectCheck(tmpRepo(drop("pytest.ini", "tests/test_a.py", "package.json", "Cargo.toml"))), "go test ./...");
    assert.equal(detectCheck(tmpRepo(drop("pytest.ini", "tests/test_a.py", "package.json", "Cargo.toml", "go.mod"))), "make test");
  });

  test("uses the given file list for the python layout instead of walking", () => {
    const root = tmpRepo({ "tests/test_a.py": "x" });
    assert.equal(detectCheck(root, []), "", "an explicit empty list hides the tests");
    assert.equal(detectCheck(tmpRepo(), ["tests/test_a.py"]), "python3 -m unittest discover -s tests -q");
  });

  test("tests inside ignored directories do not count", () => {
    assert.equal(detectCheck(tmpRepo({ "node_modules/pkg/test_x.py": "x", ".venv/lib/tests/test_y.py": "x" })), "");
  });
});

describe("checkFromPrompt", () => {
  test("Czech heading '## Ověření' with a bash block (the reference case)", () => {
    const prompt = `Oprav funkci slugify v souboru slug.py tak, aby zvládala diakritiku.\n\n## Ověření\n\n${block("python3 -m unittest discover -s tests -q")}\n`;
    assert.equal(checkFromPrompt(prompt), "python3 -m unittest discover -s tests -q");
  });

  test("Czech variants: no blank line, trailing words, unaccented, upper case, bold, colon", () => {
    const b = block("make test");
    assert.equal(checkFromPrompt(`Úkol.\n## Ověření\n${b}`), "make test");
    assert.equal(checkFromPrompt(`Úkol.\n\n### Ověření výsledku\n\nSpusť:\n\n${b}`), "make test");
    assert.equal(checkFromPrompt(`Ukol.\n\n## Overeni\n${b}`), "make test");
    assert.equal(checkFromPrompt(`Úkol.\n\n## OVĚŘENÍ\n${b}`), "make test");
    assert.equal(checkFromPrompt(`Úkol.\n\n**Ověření**\n${b}`), "make test");
    assert.equal(checkFromPrompt(`Úkol.\n\nOvěření:\n${b}`), "make test");
  });

  test("English variants", () => {
    const b = block("npm test");
    for (const heading of [
      "## Verification", "# Verification", "###### Verification", "##Verification", "## verification", "## VERIFICATION",
      "## Verification steps", "## Verify", "### How to verify", "## Acceptance", "## Acceptance check", "## Acceptance test",
      "## Check command", "## Definition of done", "**Verification**", "**Verify:**", "Verification:", "   ## Verification",
    ]) {
      assert.equal(checkFromPrompt(`Do the task.\n\n${heading}\n\n${b}\n`), "npm test", `heading ${JSON.stringify(heading)}`);
    }
  });

  test("the heading may be the very first or the very last thing in the prompt", () => {
    assert.equal(checkFromPrompt(`## Verification\n${block("make test")}`), "make test");
    assert.equal(checkFromPrompt(`Task\n## Verification\n${FENCE}\nmake test\n${FENCE}`), "make test");
  });

  test("fence info string does not matter: bash, sh, shell, console, none", () => {
    for (const lang of ["bash", "sh", "shell", "console", "", "bash title=check"]) {
      assert.equal(checkFromPrompt(`T\n\n## Verification\n${block("make test", lang)}`), "make test", `lang ${JSON.stringify(lang)}`);
    }
  });

  test("words that merely start like a keyword are not headings", () => {
    const b = block("echo no");
    for (const heading of ["## Verifications", "## Verifying", "## Ověřování", "## Overview", "## Checks", "## Testing", "## Acceptances"]) {
      assert.equal(checkFromPrompt(`Task.\n\n${heading}\n\n${b}\n`), "", `heading ${JSON.stringify(heading)}`);
    }
  });

  test("a keyword in the middle of a line is not a heading", () => {
    assert.equal(checkFromPrompt(`Please run the verification below.\n\n${block("echo no")}`), "");
    assert.equal(checkFromPrompt(`- to verify, run:\n${block("echo no")}`), "");
  });

  test("'$ ' prompts are stripped", () => {
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("$ make test")}`), "make test");
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("  $ cd app\n$   make test")}`), "set -e\ncd app\nmake test");
    assert.equal(checkFromPrompt(`T\n## Verification\n${block('test "$HOME" != ""')}`), 'test "$HOME" != ""', "a $ inside the command stays");
  });

  test("comment lines without a space after '#' are dropped", () => {
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("#!/bin/bash\n#comment\nmake test")}`), "make test");
  });

  test("comment lines ('# like this') are dropped and do not end the section", () => {
    assert.equal(checkFromPrompt(`T\n\n## Ověření\n\n${block("# spusť testy\npython3 -m pytest -q")}`), "python3 -m pytest -q");
    assert.equal(checkFromPrompt(`T\n\n## Verification\n\n${block("make build\n# then the tests\nmake test\n  # indented comment")}`), "set -e\nmake build\nmake test");
    assert.equal(checkFromPrompt(`T\n\n## Verification\n\n${block("$ # comment after a prompt\n$ make test")}`), "make test");
  });

  test("a block that holds only comments or blank lines gives nothing", () => {
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("# nothing to run\n\n   ")}`), "");
    assert.equal(checkFromPrompt(`T\n## Verification\n${FENCE}bash\n${FENCE}`), "");
  });

  test("multi-line blocks keep every command (blank lines and trailing spaces removed) and get `set -e` in front", () => {
    const prompt = `T\n\n## Verification\n\n${block("cd app   \n\nnpm run build\n  npm test  \n")}\n`;
    assert.equal(checkFromPrompt(prompt), "set -e\ncd app\nnpm run build\n  npm test");
  });

  test("`set -e` is added only when more than one command line remains", () => {
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("make test")}`), "make test");
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("# first build\n\nmake test\n\n# done")}`), "make test", "comments and blanks do not count");
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("make a && make b; make c")}`), "make a && make b; make c", "one line stays as written");
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("make a\nmake b")}`), "set -e\nmake a\nmake b");
  });

  test("CRLF line endings", () => {
    assert.equal(checkFromPrompt("Task\r\n\r\n## Verification\r\n\r\n```bash\r\nmake test\r\nmake lint\r\n```\r\n"), "set -e\nmake test\nmake lint");
  });

  test("text between the heading and the block is allowed; only the first block counts", () => {
    const prompt = `T\n\n## Verification\n\nRun this from the repository root:\n\n${block("make test")}\n\nExpected output:\n\n${block("OK", "")}\n`;
    assert.equal(checkFromPrompt(prompt), "make test");
  });

  test("the Czech heading '## Verifikace'", () => {
    const b = block("npm run build\nnpx vitest run tests/unit");
    assert.equal(checkFromPrompt(`## Úkol\nOprav EPIPE.\n\n## Verifikace\n${b}\n`), "set -e\nnpm run build\nnpx vitest run tests/unit");
    assert.equal(checkFromPrompt(`Úkol.\n\n### Verifikace (spusť vše)\n\n${block("make test")}`), "make test");
    assert.equal(checkFromPrompt(`Úkol.\n\n## VERIFIKACE\n${block("make test")}`), "make test");
    assert.equal(checkFromPrompt(`Úkol.\n\nVerifikační poznámka: nic.\n\n## Verifikace\n${block("make test")}`), "make test");
  });

  test("later blocks in the same section are added when they are tagged as shell", () => {
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("make a")}\n\nThen:\n\n${block("make b", "sh")}\n`), "set -e\nmake a\nmake b");
    assert.equal(checkFromPrompt(`T\n## Verifikace\n${block("cd app && pytest -q", "")}\n${block("! pgrep -f server", "bash")}\n${block("make lint", "zsh")}\n`),
      "set -e\ncd app && pytest -q\n! pgrep -f server\nmake lint");
    for (const lang of ["bash", "sh", "shell", "zsh", "console", "BASH"]) {
      assert.equal(checkFromPrompt(`T\n## Verification\n${block("make a")}\n${block("make b", lang)}`), "set -e\nmake a\nmake b", lang);
    }
  });

  test("a later block that is untagged or not shell is not a command (it may be sample output)", () => {
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("make a")}\n\nExpected:\n\n${block('{"ok": true}', "json")}\n`), "make a");
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("make a")}\n${block("OK", "")}\n${block("make c")}\n`), "set -e\nmake a\nmake c");
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("make a")}\n${block("3 passed", "text")}`), "make a");
  });

  test("a later shell block after the next heading belongs to another section", () => {
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("make a")}\n${block("make b")}\n\n## Notes\n${block("rm -rf build")}\n`), "set -e\nmake a\nmake b");
    assert.equal(checkFromPrompt(`T\n## Verification\n${block("make a\n# Heading-like comment\nmake a2")}\n${block("make b")}`), "set -e\nmake a\nmake a2\nmake b");
  });

  test("heading without a block → empty", () => {
    assert.equal(checkFromPrompt("Task.\n\n## Ověření\n\nSpusť testy a ověř, že projdou.\n"), "");
    assert.equal(checkFromPrompt("Task.\n\n## Verification"), "");
  });

  test("an unclosed block → empty", () => {
    assert.equal(checkFromPrompt(`T\n## Verification\n${FENCE}bash\nmake test\n`), "");
  });

  test("a block BEFORE the heading must not match", () => {
    assert.equal(checkFromPrompt(`Example:\n\n${block("echo before")}\n\n## Ověření\n\nProjdou všechny testy.\n`), "");
    assert.equal(checkFromPrompt(`Example:\n\n${block("echo before")}\n\n## Verification\n\n${block("make test")}\n`), "make test");
  });

  test("a later heading ends the section", () => {
    assert.equal(checkFromPrompt(`T\n\n## Verification\n\nAll tests pass.\n\n## Notes\n\n${block("echo notes")}\n`), "");
    assert.equal(checkFromPrompt(`T\n\n## Ověření\nVše projde.\n# Další\n${block("echo jine")}\n`), "");
    assert.equal(checkFromPrompt(`T\n\n## Verification\n${block("make test")}\n\n## Notes\n${block("echo notes")}\n`), "make test");
  });

  test("no heading at all → empty, even with blocks present", () => {
    assert.equal(checkFromPrompt(""), "");
    assert.equal(checkFromPrompt("Just fix the bug in app.py."), "");
    assert.equal(checkFromPrompt(`Run it like this:\n${block("python3 app.py")}`), "");
  });

  test("an earlier line that only starts with a keyword does not hide the real heading", () => {
    const b = block("python3 -m pytest -q");
    assert.equal(checkFromPrompt(`Acceptance criteria:\n- slugs are lower case\n- tests pass\n\n## Verification\n\n${b}\n`), "python3 -m pytest -q");
    assert.equal(checkFromPrompt(`Verify that nothing else breaks.\n\n## Popis\n\nText.\n\n## Ověření\n\n${b}\n`), "python3 -m pytest -q");
    assert.equal(checkFromPrompt(`## Acceptance\n\nAll green.\n\n## Check command\n\n${b}\n`), "python3 -m pytest -q");
  });

  test("the first heading that owns a block wins", () => {
    assert.equal(checkFromPrompt(`## Verification\n${block("make first")}\n\n## Verify\n${block("make second")}\n`), "make first");
  });

  test("heading written with decomposed (NFD) accents matches like the composed form", () => {
    const nfd = "Ověření".normalize("NFD");
    assert.notEqual(nfd, "Ověření", "the test really uses combining characters");
    assert.equal(checkFromPrompt(`Úkol.\n\n## ${nfd}\n\n${block("make test")}\n`), "make test");
    assert.equal(checkFromPrompt(`Úkol.\n\n${nfd.toUpperCase()}:\n${block("make test")}\n`), "make test");
  });

  test("the command is returned NFC-normalised as well", () => {
    const cmd = checkFromPrompt(`T\n## Verification\n${block("cat " + "příklad.txt".normalize("NFD"))}`);
    assert.equal(cmd, "cat příklad.txt");
  });

  test("a heading candidate inside a fenced code block is ignored", () => {
    const py = block("# verify input\nx = 1", "python");
    assert.equal(checkFromPrompt(`Example:\n\n${py}\n\nThen some text.\n\n${block("pytest -q")}\n`), "", "no real heading at all");
    assert.equal(checkFromPrompt(`Example:\n\n${py}\n\n## Ověření\n\n${block("pytest -q")}\n`), "pytest -q", "the real heading after it still works");
    assert.equal(checkFromPrompt(`Docs sample:\n\n${block("## Verification\nRun the suite.", "markdown")}\n\n${block("echo not-a-check")}\n`), "");
    assert.equal(checkFromPrompt(`${block("Verification: see below", "text")}\n${block("echo not-a-check")}\n`), "");
  });

  test("a heading right after a code block is outside of it", () => {
    assert.equal(checkFromPrompt(`${block("x = 1", "python")}\n## Verification\n${block("make test")}`), "make test");
    assert.equal(checkFromPrompt(`${block("x = 1", "python")}\n\n\n## Verification\n\n${block("make test")}`), "make test");
  });
});

describe("filterOutput", () => {
  test("drops blank lines, long separators, ResourceWarning and tracemalloc noise", () => {
    const text = [
      "test_a (tests.T) ... FAIL", "", "   ", "=".repeat(70), "FAIL: test_a (tests.T)", "-".repeat(70),
      "/x/y.py:3: ResourceWarning: unclosed file <_io.TextIOWrapper>", "Object allocated at (enable tracemalloc to get the traceback)",
      "AssertionError: 1 != 2", "  " + "-".repeat(20) + "  ", "FAILED (failures=1)",
    ].join("\n");
    assert.equal(filterOutput(text), "test_a (tests.T) ... FAIL\nFAIL: test_a (tests.T)\nAssertionError: 1 != 2\nFAILED (failures=1)");
  });

  test("keeps short separators and lines that merely contain dashes", () => {
    const text = `${"-".repeat(19)}\n--- a/file.py\n+++ b/file.py\n===\nkey = value ${"=".repeat(30)}\n`;
    assert.equal(filterOutput(text), `${"-".repeat(19)}\n--- a/file.py\n+++ b/file.py\n===\nkey = value ${"=".repeat(30)}`);
  });

  test("carriage returns are removed", () => {
    assert.equal(filterOutput("a\r\nb\r\n\r\nc\r\n"), "a\nb\nc");
  });

  test("line cap keeps the LAST lines", () => {
    const text = Array.from({ length: 100 }, (_, i) => `line ${i + 1}`).join("\n");
    assert.equal(filterOutput(text, 3), "line 98\nline 99\nline 100");
    assert.equal(filterOutput(text, 1), "line 100");
    assert.equal(filterOutput(text).split("\n").length, 25, "default is 25 lines");
    assert.equal(filterOutput(text).split("\n")[0], "line 76");
  });

  test("the line cap counts lines after noise removal", () => {
    assert.equal(filterOutput("a\n\n\nb\n\n\nc\n\n\n", 2), "b\nc");
  });

  test("char cap keeps the END and marks the cut with an ellipsis", () => {
    const out = filterOutput("x".repeat(50) + "TAIL", 25, 10);
    assert.equal(out, "…" + "xxxxxxTAIL");
    assert.equal(out.length, 11);
    const long = filterOutput("y".repeat(6000));
    assert.equal(long.length, 2501, "default is 2500 characters plus the ellipsis");
    assert.ok(long.startsWith("…"));
  });

  test("text within both limits is returned unchanged", () => {
    assert.equal(filterOutput("one\ntwo"), "one\ntwo");
    assert.equal(filterOutput("x".repeat(10), 25, 10), "x".repeat(10), "exactly at the cap: no ellipsis");
    assert.equal(filterOutput(""), "");
    assert.equal(filterOutput("\n\n\n"), "");
  });

  test("a cap of zero shows nothing instead of everything", () => {
    assert.equal(filterOutput("a\nb\nc", 0), "");
    assert.ok(!filterOutput("abcdef", 25, 0).includes("abcdef"), "maxChars 0 must not return the whole text");
    assert.ok(filterOutput("abcdef", 25, 0).length <= 1);
  });
});

describe("runCheck", () => {
  test("passing command", () => {
    const r = runCheck("true", tmpRepo(), RUN);
    assert.deepEqual({ ok: r.ok, code: r.code, timedOut: r.timedOut, tail: r.tail }, { ok: true, code: 0, timedOut: false, tail: "" });
    assert.equal(typeof r.ms, "number");
    assert.ok(r.ms >= 0 && r.ms < 10000);
  });

  test("failing command reports its exit code", () => {
    const r = runCheck("exit 3", tmpRepo(), RUN);
    assert.deepEqual({ ok: r.ok, code: r.code, timedOut: r.timedOut }, { ok: false, code: 3, timedOut: false });
    assert.equal(runCheck("false", tmpRepo(), RUN).code, 1);
  });

  test("an unknown command fails with 127 and the shell's message in the tail", () => {
    const r = runCheck("definitely-not-a-command-xyz", tmpRepo(), RUN);
    assert.equal(r.ok, false);
    assert.equal(r.code, 127);
    assert.match(r.tail, /not found/);
  });

  test("the tail captures stdout and stderr", () => {
    const r = runCheck("echo to-stdout; echo to-stderr >&2; exit 1", tmpRepo(), RUN);
    assert.equal(r.ok, false);
    assert.deepEqual(r.tail.split("\n").sort(), ["to-stderr", "to-stdout"]);
  });

  test("the tail is filtered and capped by tailLines / tailChars", () => {
    assert.equal(runCheck("seq 1 100", tmpRepo(), { ...RUN, tailLines: 3 }).tail, "98\n99\n100");
    const capped = runCheck("printf 'aaaaaaaaaaaaaaaaaaaaEND'", tmpRepo(), { ...RUN, tailChars: 5 });
    assert.equal(capped.tail, "…aaEND");
    assert.equal(runCheck("echo; echo ==============================; echo real", tmpRepo(), RUN).tail, "real");
  });

  test("cwd is respected", () => {
    const root = tmpRepo({ "marker.txt": "in-the-right-place\n", "sub/inner.txt": "x" });
    assert.equal(runCheck("cat marker.txt", root, RUN).tail, "in-the-right-place");
    assert.equal(runCheck("test -f marker.txt", root, RUN).ok, true);
    assert.equal(runCheck("test -f marker.txt", tmpRepo(), RUN).ok, false);
    assert.equal(runCheck("pwd -P", root, RUN).tail, root);
  });

  test("the command runs in bash: pipes, &&, variables, multi-line scripts", () => {
    const root = tmpRepo();
    assert.equal(runCheck("printf 'b\\na\\n' | sort | head -1", root, RUN).tail, "a");
    assert.equal(runCheck("true && echo yes", root, RUN).tail, "yes");
    assert.equal(runCheck("X=5\necho $((X * 2))", root, RUN).tail, "10");
    assert.equal(runCheck("[[ abc == a* ]]", root, RUN).ok, true, "bash-only syntax works");
  });

  test("PYTHONDONTWRITEBYTECODE is set for the check, the rest of the environment is inherited", () => {
    const r = runCheck('echo "$PYTHONDONTWRITEBYTECODE"; test -n "$PATH"', tmpRepo(), RUN);
    assert.equal(r.ok, true);
    assert.equal(r.tail, "1");
  });

  test("timeout → timedOut true and ok false, well before the command would end", () => {
    const r = runCheck("sleep 5", tmpRepo(), { ...RUN, timeoutMs: 300 });
    assert.equal(r.timedOut, true);
    assert.equal(r.ok, false);
    assert.ok(r.ms >= 250 && r.ms < 4000, `took ${r.ms} ms`);
  });

  test("timeout keeps the output printed before the kill", () => {
    const r = runCheck("echo started; exec sleep 5", tmpRepo(), { ...RUN, timeoutMs: 300 });
    assert.equal(r.timedOut, true);
    assert.equal(r.ok, false);
    assert.equal(r.tail, "started");
  });

  const NO_PGREP = hasCommand("which", ["pgrep"]) ? false : "pgrep is not available";
  /** Runs `make(marker)` with a 300 ms timeout and returns the pids that still match the marker afterwards. */
  const survivors = (n: number, make: (sleep: string) => string) => {
    const marker = `sleep ${n}.${process.pid}`;   // unique command line; ends by itself after n seconds
    try {
      const r = runCheck(make(marker), tmpRepo(), { ...RUN, timeoutMs: 300 });
      assert.equal(r.timedOut, true);
      assert.equal(r.ok, false);
      return { r, alive: spawnSync("pgrep", ["-f", marker], { encoding: "utf8" }).stdout.trim() };
    } finally {
      spawnSync("pkill", ["-f", marker]);
    }
  };

  test("a timed-out compound command leaves no child process behind", { skip: NO_PGREP }, () => {
    const { r, alive } = survivors(4, (sleep) => `echo started; ${sleep}; echo never`);
    assert.equal(alive, "", "the sleep started by the check is still running");
    assert.equal(r.tail, "started");
    assert.ok(r.ms < 2500, `took ${r.ms} ms`);
  });

  test("a timed-out pipeline leaves no child process behind", { skip: NO_PGREP }, () => {
    assert.equal(survivors(4, (sleep) => `${sleep} | cat`).alive, "");
  });

  test("a timed-out runner with nested and background children leaves nothing behind", { skip: NO_PGREP }, () => {
    assert.equal(survivors(4, (sleep) => `bash -c '${sleep} & ${sleep}; wait' | cat; echo never`).alive, "");
  });

  test("a child that ignores SIGTERM is killed all the same", { skip: NO_PGREP }, () => {
    const { r, alive } = survivors(6, (sleep) => `trap '' TERM; bash -c "trap '' TERM; ${sleep}"`);
    assert.equal(alive, "");
    assert.ok(r.ms < 5000, `took ${r.ms} ms`);
  });

  test("the wrapper does not change exit codes, output or stdin of ordinary commands", () => {
    const root = tmpRepo();
    for (const code of [0, 1, 2, 77, 127, 200, 255]) assert.equal(runCheck(`exit ${code}`, root, RUN).code, code);
    assert.equal(runCheck("true", root, RUN).tail, "", "no job-control notice leaks into the output");
    assert.equal(runCheck("echo only-this; exit 4", root, RUN).tail, "only-this");
    assert.equal(runCheck("echo warn >&2", root, RUN).tail, "warn", "stderr of the command still arrives");
    assert.equal(runCheck("cat; echo stdin-is-empty", root, RUN).tail, "stdin-is-empty", "stdin is at EOF, nothing blocks");
    assert.equal(runCheck("false; true", root, RUN).ok, true, "the status is that of the last command");
    assert.equal(runCheck("(exit 9)", root, RUN).code, 9);
  });

  test("the command text needs no quoting: quotes, $, backticks, newlines and backslashes survive", () => {
    const root = tmpRepo();
    assert.equal(runCheck(`echo "it's \\"double\\" and 'single'"`, root, RUN).tail, `it's "double" and 'single'`);
    assert.equal(runCheck("A='x y'; echo \"<$A>\" `echo tick` $(echo dollar)", root, RUN).tail, "<x y> tick dollar");
    assert.equal(runCheck("printf '%s\\n' 'a\\b' '$HOME' '!'", root, RUN).tail, "a\\b\n$HOME\n!");
    assert.equal(runCheck("cat <<'EOF'\nline $1\nEOF", root, RUN).tail, "line $1");
  });

  test("a job that dies from a signal is a failure with 128+signal, not a timeout", () => {
    const r = runCheck("bash -c 'kill -SEGV $$'", tmpRepo(), RUN);
    assert.deepEqual({ ok: r.ok, code: r.code, timedOut: r.timedOut }, { ok: false, code: 139, timedOut: false });
  });

  test("a SIGTERM from elsewhere is a failure, not a timeout, and takes the job down", { skip: NO_PGREP }, () => {
    const marker = `sleep 4.${process.pid}`;
    try {
      // $$ is the wrapper bash (not this test process): the signal goes to what the harness started
      const r = runCheck(`( sleep 0.2; kill -TERM $$ ) & ${marker}`, tmpRepo(), RUN);
      assert.deepEqual({ ok: r.ok, code: r.code, timedOut: r.timedOut }, { ok: false, code: 143, timedOut: false });
      assert.equal(spawnSync("pgrep", ["-f", marker], { encoding: "utf8" }).stdout.trim(), "");
    } finally {
      spawnSync("pkill", ["-f", marker]);
    }
  });

  test("a command killed by another signal is a failure, not a timeout", () => {
    const r = runCheck("kill -9 $$", tmpRepo(), RUN);
    assert.equal(r.ok, false);
    assert.equal(r.timedOut, false);
    assert.equal(r.code, null);
  });

  test("a multi-line check from the prompt fails as soon as one line fails", () => {
    const root = tmpRepo({ "present.txt": "x" });
    const cmd = checkFromPrompt(`T\n## Verification\n${block("test -f missing.txt\necho second-line-ok")}`);
    assert.equal(cmd, "set -e\ntest -f missing.txt\necho second-line-ok");
    const r = runCheck(cmd, root, RUN);
    assert.deepEqual({ ok: r.ok, code: r.code, tail: r.tail }, { ok: false, code: 1, tail: "" }, "stops at the first line");
    const pass = runCheck(checkFromPrompt(`T\n## Verification\n${block("test -f present.txt\necho second-line-ok")}`), root, RUN);
    assert.deepEqual({ ok: pass.ok, tail: pass.tail }, { ok: true, tail: "second-line-ok" });
    const last = runCheck(checkFromPrompt(`T\n## Verification\n${block("echo first\ntest -f missing.txt")}`), root, RUN);
    assert.deepEqual({ ok: last.ok, tail: last.tail }, { ok: false, tail: "first" });
  });
});
