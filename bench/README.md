# Benchmark

Tasks × variants × modes × repetitions, strictly one agent run at a time.

```bash
cp config.example.json config.json          # set pi binary, provider, model, agent dir
python3 run.py base,pack,autocheck,terminal,hmm --reps 3 --suite short --out results/my_short.jsonl
python3 analyze.py results/my_short.jsonl --variants base,pack,autocheck,terminal,hmm --mode ticket --exclude-infra
```

## Layout

| Path | What |
|---|---|
| `tasks/short/` | 13 small tasks (1–6 files to change), 4–8 turns for an unassisted ~35B model |
| `tasks/long/` | 4 larger tasks (6–7 files to change, 21–25 tests), 10–40 turns unassisted |
| `reference/` | reference solutions of the long tasks (never shown to the agent) |
| `variants.json` | what each variant adds to the baseline command line |
| `prompts/` | the worker system prompt and the HarnessMM authoring contracts |
| `ext/` | benchmark-only extensions: tool-call cap, terminal-only tool |
| `hmm/` | patched copy of Microsoft's `pi-harnessmm` (Apache-2.0), see `hmm/CHANGES-pi-autocheck.md` |
| `results/` | raw results, one JSON object per run |
| `run.py`, `analyze.py` | runner and table generator |

A task is `repo/` (starting state), `ticket.md` (the prompt; `{CWD}` becomes the working copy's path) and
`verify.sh` (exit 0 = solved). Tickets are written in Czech, the language of the fleet they were modelled on.

## Variants

| Variant | Tools | Adds |
|---|---|---|
| `base` | pi built-ins (read, edit, write, bash, …) | nothing |
| `pack` | built-ins | context pack only (`AUTOCHECK_LOOP=0`) |
| `autocheck` | built-ins | context pack, check loop, guards |
| `terminal` | one `terminal` tool | context pack only; HarnessMM's own baseline setting |
| `hmm` | `terminal` + `author_bank` | context pack + HarnessMM v6 controller with structured plan authoring |

## Modes

- `ticket`: the prompt ends with a `## Ověření` block that gives the verification command.
- `free`: that block is cut off. The agent has to work out how to check its work.

## Rules the runner enforces

- One run at a time; variants alternate inside a task, so all variants see the same server conditions.
- A run is never killed and has no timeout; a cap on tool calls (70) ends runaway runs softly.
- Success is decided by `verify.sh` on a **clean copy of the tests**, so editing tests cannot produce a pass;
  changed tests are recorded (`tests_changed`).
- Runs that hit a server outage (a connection error, a request the server aborted, an engine error) are flagged
  `infra` and can be excluded in the analysis; they are always listed. `--retry-infra` repeats them and keeps
  the outage rows in the file.
- The runner resumes: finished (variant, mode, task, repetition) combinations are skipped.
