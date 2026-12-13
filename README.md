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
pi install git:github.com/OWNER/pi-autocheck        # or: pi -e ./pi-autocheck for one run
```

Requires pi ≥ 1.1 (measured and tested on 1.10.0) and Node ≥ 22.19. No configuration is needed for a repository with recognisable tests.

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

## Development

```bash
npm install
npm test            # unit tests (node:test), no model needed
npm run typecheck
```

The benchmark that produced the numbers in the study lives in [`bench/`](bench/README.md).

## Licence

MIT. `bench/hmm/` is a patched copy of Microsoft's `pi-harnessmm` (Apache-2.0); see the notice there.
