# How pi-autocheck works

This document describes what the extension does at each point of an agent run, exactly as the code does it. The user-facing summary is in the [README](../README.md); the measurements are in [STUDY.md](../STUDY.md).

The code is two files:

| File | Content |
|---|---|
| [`src/core.ts`](../src/core.ts) | pure, synchronous helpers with no dependency on pi: configuration, file listing, change detection, check detection, check execution, output filtering, the context pack |
| [`src/index.ts`](../src/index.ts) | the extension itself: the pi event handlers and the `set_check` tool |

## One agent run, step by step

```text
user prompt
   │
   ▼
before_agent_start ── resolve the check ── build the context pack ── run the check once (baseline)
   │                   └─ one message to the model: pack + check + current result
   ▼
model turn ──► tool calls (edit, write, bash …)
   │              └─ tool_call: bash without a timeout gets one; protected paths are refused
   ▼
turn_end ──── reply cut by the output limit, no tool call?  → "continue in smaller steps"   (length guard)
   │          files changed?  → run the check → one short message with the result           (check loop)
   ▼
… more turns …
   ▼
agent_before_settle ── check still failing?  → "fix it before finishing", the run continues  (settle guard)
   │                   files changed but no check known?  → ask once for `set_check`
   ▼
final answer
```

Everything the harness tells the model arrives as a message of the custom type `autocheck`, so it is visible in the session and easy to filter in logs.

## 1. Where the check command comes from

The check is any shell command whose exit code 0 means "the task is done". The first source that yields a command wins:

| Order | Source | Details |
|---|---|---|
| 1 | `AUTOCHECK_CMD` | Fixed for the whole session. The model cannot replace it. |
| 2 | The prompt | The code blocks under a heading such as `## Verification` (rules below). Fixed for the run. Off with `AUTOCHECK_FROM_PROMPT=0`. |
| 3 | Detection | Guessed from the repository layout. Off with `AUTOCHECK_DETECT=0`. |
| 4 | The model | The `set_check` tool. Only offered when nothing above produced a command, or when a detected check passes before any change. |

**Prompt block.** Recognised headings (case-insensitive, with or without `#` or `**`): `Verification`, `Verify`, `How to verify`, `Acceptance`, `Acceptance check`, `Acceptance test`, `Check command`, `Definition of done`, and the Czech `Ověření` and `Verifikace`. The block must come before the next heading. The check is the first block of that section plus every later block of the same section that is tagged as shell (`bash`, `sh`, `shell`, `zsh`, `console`); a later block without a tag is left out, because it is as likely to be sample output as a command. Lines starting with `#` and a leading `$ ` are dropped. When the block has several command lines they run under `set -e`, so the first failing line fails the check. A heading-like line inside a code block is ignored.

**Detection.** In this order:

| Found in the repository | Command |
|---|---|
| `pytest.ini`, `conftest.py`, `[tool.pytest` in `pyproject.toml`, `[tool:pytest]` in `setup.cfg` | `python3 -m pytest -q` |
| `tests/test*.py` or `test/test*.py` that unittest can discover | `python3 -m unittest discover -s tests -q` |
| `test_*.py` in the root | `python3 -m unittest discover -q` |
| `*_test.py` in the root | `python3 -m unittest discover -q -p '*_test.py'` |
| a `test` script in `package.json` | `pnpm test`, `yarn test`, `bun run test` or `npm test --silent`, by lockfile |
| `Cargo.toml` | `cargo test -q` |
| `go.mod` | `go test ./...` |
| a `test:` target in `Makefile` | `make test` |

**A check that passes before any change** proves nothing about the task. The model is told so. If the check was detected or declared by the model, it is invited to declare a better one; if it was fixed by you or by the prompt, it is told to verify the task itself.

## 2. The context pack

Built once, at the start of the first run of a session, and sent together with the check result.

1. **File list.** `git ls-files` (tracked and untracked, ignore rules applied) when the directory is a git repository, otherwise a directory walk. Dependency and build directories (`node_modules`, `.venv`, `dist`, `target`, `__pycache__` and similar) are always skipped. Symlinks to directories are not followed. At most 5 000 files are listed.
2. **Eligible files.** Text files (no NUL byte in the first 8 KiB) that are not empty and not larger than `AUTOCHECK_PACK_FILE_BYTES` (16 000).
3. **Order.** Files the prompt names (a path, or a file name that is unique in the repository), then test files, then the remaining sources, small files first.
4. **Budget.** Files are added in that order while they fit into `AUTOCHECK_PACK_BYTES` (60 000). A file that does not fit is skipped, and smaller ones after it may still enter.
5. **Output.** The file tree (the first 400 paths when there are more), then each included file under its path in a fenced block. The fence is always longer than the longest run of backticks in the file.

When every non-empty file fits, the heading says "the whole repository" and the system note tells the model not to list directories or re-read files. Otherwise it says how many files are included and only asks the model not to re-read those.

## 3. The check loop

After every turn the extension compares a fingerprint of the repository with the previous one. The fingerprint covers the path, size, modification time and mode of every listed file, so a new file, a deleted file and a `chmod` all count as a change.

- **Nothing changed:** nothing happens. A turn that only read files costs no check and no message.
- **Something changed:** the check runs once, and the model gets one message:
  - `the check PASSED. Do not run it again. If the task is complete, write the final answer now.`
  - `the check FAILED (exit code N).` followed by the filtered end of the output.
  - `the check timed out after N s; the harness will not run it again.`

**A check that passed before any change.** Its passing again proves nothing, so the model is not told to finish. The first pass after an edit produces one message (`the check still passes. It also passed before your changes, so it does not prove the task.`), later passes are silent. A failure is reported as usual, and so is the recovery from it (`passes again`).

**A slow check.** When a run of the check took longer than `AUTOCHECK_SLOW_MS` (30 s), the harness stops running it after every turn. It runs at the start and when the agent is about to finish; the baseline message and the system note say so and suggest a narrower command for quick feedback. `AUTOCHECK_SLOW_MS=0` switches this off.

**How the check is executed.** Through `bash`, in its own process group, with the working directory of the agent. On a timeout (`AUTOCHECK_TIMEOUT_MS`, two minutes) the whole group is terminated, including pipelines and child processes of test runners. A check that timed out is switched off for the rest of the run. `PYTHONDONTWRITEBYTECODE=1` is set so that Python checks do not litter the repository with caches that would look like changes. The fingerprint is taken again after the check, so files the check itself creates do not trigger another run.

**What the model sees of the output.** The last `AUTOCHECK_TAIL_LINES` (25) informative lines, at most `AUTOCHECK_TAIL_CHARS` (2 500) characters. Blank lines, separator rules and `ResourceWarning`/`tracemalloc` noise are dropped first.

## 4. The settle guard

When the agent is about to finish, the extension looks at the check once more.

- The check fails → the model is told `you are about to finish, but the check FAILED … (attempt 1 of 2)` and the run continues. This happens at most `AUTOCHECK_SETTLE_LOOPS` (2) times per run; after that the agent may finish with a failing check.
- Files were changed but no check is known → the model is asked once to call `set_check`, or to say in one sentence why there is none.
- Nothing was changed and the check was merely detected → nothing happens. The prompt was a question, not a task.

The guard only acts on a normal completion, not on an aborted or failed run.

## 5. The length guard

A reply that hits the output limit before it contains any tool call would normally end the run with nothing done. The extension answers it with `your last reply hit the output limit before any tool call, so nothing was changed. Do not plan the whole change at once. Make the next edit now…` and lets the run continue, at most `AUTOCHECK_LENGTH_LOOPS` (2) times. In the benchmark this message rescued all three runs in which it fired.

## 6. The command timeout

pi's `bash` tool has no default timeout, so a command of the model's own that never returns (an endless loop, a program waiting for input) holds the run forever. Every `bash` call that does not set a timeout itself gets `AUTOCHECK_BASH_TIMEOUT` seconds (300). The model then reads "timed out" in the tool result and carries on. A call that sets its own timeout keeps it. `0` switches this off.

## 7. Protected paths

`AUTOCHECK_PROTECT=tests/,package-lock.json` makes the `edit` and `write` tools refuse those paths with a message that tells the model to change the implementation instead. A fragment ending in `/` matches that directory anywhere in the path; any other fragment matches the path itself, the end of a longer path, or a leading directory. Matching is case-insensitive and works on the normalised path. This is a guard against a model "fixing" the tests, not a security boundary: a shell command can still write anywhere.

## 8. The `set_check` tool

`set_check(command)` lets the model declare the check when none is known. The harness runs it immediately, returns the result, and re-runs it after every later turn that changed files.

If the check is fixed (by `AUTOCHECK_CMD` or the prompt), the tool does not replace it. Models call it anyway, meaning "run the check now", so it runs the fixed check and returns its current result. The one exception is a fixed check that timed out and was switched off: then the model may declare another.

## 9. The system note

With `AUTOCHECK_SYSTEM_NOTE=1` (default) a short section is appended to the system prompt. It tells the model, depending on the situation: that the repository (or the most relevant files) is attached and need not be re-read; that the harness runs the check and the model should not; that it should answer as soon as the check passes; or that it should call `set_check` once. It always asks for independent edits in one turn.

## Modes

| Setting | Effect |
|---|---|
| default | everything above |
| `AUTOCHECK_LOOP=0` | pack-only: the context pack and `AUTOCHECK_PROTECT`, nothing else. No check, no guards, no `set_check`, no command timeout. |
| `AUTOCHECK_PACK=0` | no context pack; the check loop and the guards stay |
| `AUTOCHECK_ATTACH=prompt` | the pack and the check result are appended to the user's prompt instead of being sent as a separate message. Measured: no difference in turns, output tokens or time. |

## State and its lifetime

The extension keeps its state per pi session, in memory: the current check and where it came from, the last fingerprint, the last check result, and the counters of the two guards. The counters are reset at the start of every agent run. The context pack is built once per session; a later prompt in the same session gets the check result but not a second pack. Nothing is written to disk.

## Known limitations

- The pack is built once and is not refreshed when files change; the model sees its own edits through the tool results, as usual.
- Nested git repositories and submodules are not walked into.
- Detection covers common Python, JavaScript, Rust, Go and Make layouts only. Anything else needs `AUTOCHECK_CMD`, a prompt block or `set_check`.
- The check runs after every turn that changed files. It must be fast and free of side effects.
- Platforms: developed and measured with pi on macOS. The check needs `bash` with job control; killing a timed-out check together with its child processes has been verified on macOS only. Windows is untested.
- The check command runs with the agent's rights. See *Security* in the README.

## Tests

`npm test` runs 285 tests with Node's built-in runner; no model and no network are needed.

| File | Covers |
|---|---|
| `test/core.files.test.ts` | configuration, file listing (git and walk), text detection, fingerprints, protected paths |
| `test/core.check.test.ts` | check detection, the prompt block parser, output filtering, check execution and timeouts |
| `test/core.pack.test.ts` | files named in the prompt, pack order, budgets, fences, the system note |
| `test/index.test.ts` | the extension against a fake `pi`: every handler, every message, both attach modes, pack-only mode, the guards and their limits |

Two tests are marked `todo`. They pin down two known limitations: when a directory walk hits the 5 000-file limit it fills the list in directory order before sorting, and git reports an untracked nested repository as a single directory, so its files are invisible to the pack and to change detection.
