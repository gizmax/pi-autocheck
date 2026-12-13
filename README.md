# pi-autocheck

An extension for the [pi coding agent](https://github.com/earendil-works/pi) that does the routine work around a coding task **for** the model, so a local model does not spend turns on it.

A coding agent on a ~35B local model spends most of its turns on routine: listing the directory, reading files one at a time, running the tests, reading the output, running them again "to be sure". Every one of those turns re-sends the whole conversation. `pi-autocheck` moves that routine out of the model and into the harness:

1. **Context pack.** Before the first request the harness attaches the file tree, the relevant files (the whole repository when it is small) and the *current* result of the check command. The model starts with the failing test output in front of it.
2. **Check loop.** After every turn in which files changed, the harness runs the check itself and reports the result once, short and filtered. The model never has to run the tests.
3. **Settle guard.** The agent may not finish while the check fails (bounded number of retries).
4. **Length guard.** A reply that was cut by the output limit before any tool call is continued with a nudge instead of ending the run.
5. **Command timeout.** A shell command of the model's own that never returns (an endless loop, a program waiting for input) is stopped after five minutes instead of holding the run forever.

The check command comes from, in this order: `AUTOCHECK_CMD`, a fenced block under a "Verification" heading in the prompt, detection from the repository layout, or the model itself through the `set_check` tool.

## What it did in our measurements

Two 35B local models, 17 tasks with tests, 834 runs ([STUDY.md](STUDY.md) has the method, the tables and the limits).

| Against the unassisted agent | Result |
|---|---|
| Model turns | 37 to 71 % fewer |
| Failed runs | 0 of 170, against 3 of 170 |
| Wall time | no reliable change (−20 to +28 %) |
| Long tasks on the slower model, time per solved task | 578 s against 686 s |

Against Microsoft's HarnessMM on the same tasks: the same number of turns, 11 to 36 % fewer output tokens, 4 to 35 % less time, and 0 failed runs against 8 of 170. HarnessMM is built for a different case (long command sequences, expensive round trips); the study says where each approach fits.

## Install

```bash
pi install git:github.com/gizmax/pi-autocheck
```

Or, without installing, for one run from a clone:

```bash
git clone https://github.com/gizmax/pi-autocheck
pi -e ./pi-autocheck -p "your task"
```

Requires pi ≥ 1.1 (measured and tested on 1.10.0), Node ≥ 22.19 and `bash`. No configuration is needed for a repository with recognisable tests.

Developed and measured with pi running on macOS. Linux should behave the same, but the part that kills a timed-out check together with its child processes has only been verified on macOS. Windows is untested.

## Quick start

In a repository with tests, give pi a task the way you always do:

```bash
cd my-project
pi -p "slugify() must strip diacritics and must not return leading or trailing dashes"
```

The extension finds the test command, attaches the files and the failing test output to the first request, re-runs the tests after every turn that changed files, and sends the agent back if it tries to finish while they fail. You will see its messages in the session, prefixed with `autocheck:`.

If the check is not the project's test suite, name it:

```bash
AUTOCHECK_CMD="make lint test" pi -p "…"
```

or put it into the task itself, which is handy for tickets written by another agent or a script:

````markdown
Fix the rounding in `invoice/total.py`.

## Verification
```bash
python3 -m pytest tests/test_total.py -q
```
````

To keep the agent away from the tests:

```bash
AUTOCHECK_PROTECT=tests/ pi -p "…"
```

## How the check is found

| Source | When | Example |
|---|---|---|
| `AUTOCHECK_CMD` | you know the command | `AUTOCHECK_CMD="make test" pi -p "…"` |
| Prompt block | your tickets carry their verification | a fenced block under `## Verification` (also `Verify`, `Acceptance`, `Definition of done`, `Ověření`) |
| Detection | the repository has tests | pytest markers, `tests/test_*.py`, `package.json` test script, `Cargo.toml`, `go.mod`, `make test` |
| `set_check` tool | nothing above applies | the model declares the command once; the harness runs it from then on |

A check from `AUTOCHECK_CMD` or from the prompt is fixed: the model cannot replace it.

## Configuration

All settings are environment variables.

| Variable | Default | Meaning |
|---|---|---|
| `AUTOCHECK_CMD` | – | Check command (exit code 0 = done). Wins over everything else. |
| `AUTOCHECK_FROM_PROMPT` | `1` | Read the check from a "Verification" block in the prompt. |
| `AUTOCHECK_DETECT` | `1` | Detect the project's test command. |
| `AUTOCHECK_LOOP` | `1` | `0` = context pack only: no check, no guards, no `set_check` tool. |
| `AUTOCHECK_PACK` | `1` | Attach the context pack. |
| `AUTOCHECK_PACK_BYTES` | `60000` | Byte budget for file contents in the pack. |
| `AUTOCHECK_PACK_FILE_BYTES` | `16000` | Largest single file that may enter the pack. |
| `AUTOCHECK_SETTLE_LOOPS` | `2` | How many times the agent is sent back when it tries to finish with a failing check. |
| `AUTOCHECK_LENGTH_LOOPS` | `2` | How many times a reply cut by the output limit is continued. |
| `AUTOCHECK_TIMEOUT_MS` | `120000` | Check timeout. A check that times out is not run again. |
| `AUTOCHECK_SLOW_MS` | `30000` | A check that took longer than this runs only at the start and when the agent is about to finish, not after every turn. `0` = off. |
| `AUTOCHECK_TAIL_LINES` / `AUTOCHECK_TAIL_CHARS` | `25` / `2500` | How much check output the model sees. |
| `AUTOCHECK_PROTECT` | – | Comma-separated path fragments the `edit`/`write` tools may not touch, e.g. `tests/`. |
| `AUTOCHECK_SYSTEM_NOTE` | `1` | Append a short section to the system prompt that tells the model what the harness does. |
| `AUTOCHECK_ATTACH` | `message` | Where the pack and the check result go: `message` = a separate message after the prompt, `prompt` = appended to the prompt itself. Both cost the same in our measurements. |
| `AUTOCHECK_BASH_TIMEOUT` | `300` | Timeout in seconds given to the model's own `bash` calls that set none (pi has no default). `0` = off. A call that sets its own timeout keeps it. |

## What the model sees

Before the first request (one message):

````text
## Context pack (attached by the harness: the whole repository)
### File tree (4 files)
…
### textutil/slug.py
…
## Check (detected from the repository)
```
python3 -m unittest discover -s tests -q
```
Current result: FAILED (exit code 1)
…last 25 informative lines of the output…
````

After a turn that changed files (one message, never one per edit):

```text
autocheck: files changed in this turn and the check PASSED. Do not run it again. If the task is complete, write the final answer now.
```

## Security

The check command is executed by the harness with the same rights as the agent's own shell tool. With `AUTOCHECK_FROM_PROMPT=1` that command is taken from the prompt, so treat prompts like code you run: do not feed untrusted prompts to an agent that has a shell, with or without this extension. Set `AUTOCHECK_FROM_PROMPT=0` to accept only your own `AUTOCHECK_CMD` and detected test commands.

`AUTOCHECK_PROTECT` covers the `edit` and `write` tools only; a shell command can still write anywhere the agent can.

## When it helps, and when it does not

- It helps most when the model would otherwise read files one by one and run the tests itself, and when the conversation is long (every saved turn saves a full re-send).
- It needs a check that is fast and free of side effects. A test suite that takes minutes, sends e-mail or writes to a production database must not run after every turn.
- A check that passes before any change tells the harness nothing. The model is told so and has to verify its work itself.
- The context pack costs input tokens on every request. With a prefix cache (vLLM, llama.cpp, MLX servers) this is nearly free; with a provider that bills every input token it is a trade.
- Known limitations: nested git repositories are not walked into, and the pack is built once, at the start.

## Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| No `autocheck:` message at all | the extension is not loaded, or nothing was recognised as a check and no file fits the pack | check `pi list`; set `AUTOCHECK_CMD` |
| "It passes before any change" | the check does not cover the task (the new behaviour has no test yet) | let the model write the test first, or give a check that fails |
| The wrong command was detected | detection goes by repository layout | `AUTOCHECK_CMD`, or a `## Verification` block in the prompt |
| "the check timed out … will not run it again" | the check took longer than `AUTOCHECK_TIMEOUT_MS` | raise the timeout, or use a faster subset of the tests as the check |
| The run ends with a failing check | the settle guard sends the agent back at most `AUTOCHECK_SETTLE_LOOPS` times | raise it, or accept that the task needs you |
| The model re-reads files that are in the pack | some models ignore the note | harmless; it costs turns, not correctness |
| A reply is cut at the output limit again and again | the model plans the whole change in one reply | raise the model's output limit to at least 32k tokens and cap its thinking |
| Very large first request | the whole repository fits the 60 kB budget | lower `AUTOCHECK_PACK_BYTES`; with a prefix cache the pack is paid once |

## Documentation

| Document | Content |
|---|---|
| [STUDY.md](STUDY.md) | the measurements: method, tables, failure modes, limits, and a guide to checking the result on your own model |
| [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) | what the extension does at each point of a run, rule by rule |
| [bench/README.md](bench/README.md) | the benchmark: tasks, variants, runner, result format, analysis |
| [CHANGELOG.md](CHANGELOG.md) | versions |
| [CONTRIBUTING.md](CONTRIBUTING.md) | development, bug reports, sharing a measurement |

## Development

```bash
npm install
npm test            # unit tests (node:test), no model needed
npm run typecheck
```

The benchmark that produced the numbers in the study lives in [`bench/`](bench/README.md).

## Author and licence

Written by Tomáš Pflanzer. If you use the extension or the measurements, [CITATION.cff](CITATION.cff) has the reference.

MIT. `bench/hmm/` is a patched copy of Microsoft's `pi-harnessmm` (Apache-2.0); see the notice there.
