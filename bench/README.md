# Benchmark

The benchmark behind [STUDY.md](../STUDY.md): tasks × variants × modes × repetitions, strictly one agent run at a time. It needs Python 3.10 or newer (standard library only), `bash`, the [pi coding agent](https://github.com/earendil-works/pi) and a model server pi can reach.

## Quick start

```bash
cd bench
cp config.example.json config.json          # set the pi binary, provider, model and agent directory
python3 run.py base,autocheck --reps 2 --suite short --out results/mine.jsonl
python3 analyze.py results/mine.jsonl --variants base,autocheck --mode ticket --exclude-infra
python3 analyze.py results/mine.jsonl --variants base,autocheck --mode free --exclude-infra
```

That is 104 runs (13 tasks × 2 variants × 2 modes × 2 repetitions). On a 35B local model it takes about an hour.

## Layout

| Path | What |
|---|---|
| `tasks/short/` | 13 small tasks (one to six files to change); an unassisted ~35B model needs 3 to 18 turns |
| `tasks/long/` | 4 larger tasks (six or seven files to change, 21 to 25 tests); 7 to 61 turns unassisted |
| `reference/` | reference solutions of the long tasks (never shown to the agent) |
| `variants.json` | what each variant adds to the baseline command line |
| `prompts/` | the worker system prompt and the HarnessMM authoring contracts |
| `ext/` | benchmark-only extensions: the tool-call cap and the terminal-only tool |
| `hmm/` | patched copy of Microsoft's `pi-harnessmm` (Apache-2.0), see [`hmm/CHANGES-pi-autocheck.md`](hmm/CHANGES-pi-autocheck.md) |
| `results/` | raw results (one JSON object per run) and the generated tables |
| `run.py` | the runner |
| `analyze.py`, `summary.py`, `charts.py`, `claims.py`, `make_tables.sh` | analysis, see below |

## Tasks

A task is a directory with three things:

| Item | Meaning |
|---|---|
| `repo/` | the starting state of the repository, tests included |
| `ticket.md` | the prompt. `{CWD}` is replaced by the path of the working copy. It ends with a `## Ověření` (or `## Verification`) heading and a fenced block with the command that verifies the work. |
| `verify.sh` | called as `verify.sh <working copy>`; exit code 0 means solved |

The tickets are written in Czech, the language of the tickets they were modelled on. Code, identifiers and every harness message are in English.

**Adding your own task.** Create `tasks/<suite>/<name>/` with those three items and run the runner with `--tasks <name>`. A good task has tests that fail at the start, a ticket that states the requirement without giving the solution, and a `verify.sh` that runs in seconds. Five real tickets from your own backlog tell you more than our seventeen synthetic ones.

## Variants

`variants.json` maps a variant name to extra pi arguments, environment variables and system-prompt files. `{ROOT}` is the repository root, `{BENCH}` this directory.

| Variant | Tools | Adds |
|---|---|---|
| `base` | pi built-ins (read, edit, write, bash, …) | nothing |
| `pack` | built-ins | context pack only (`AUTOCHECK_LOOP=0`) |
| `autocheck` | built-ins | context pack, check loop, guards |
| `terminal` | one `terminal` tool | context pack only; HarnessMM's own baseline setting |
| `hmm` | `terminal` + `author_bank` | context pack + HarnessMM v6 controller with structured plan authoring |

**Adding a variant.** Add an entry:

```json
"mine": {
  "args": ["-e", "{ROOT}/src/index.ts"],
  "env": {"AUTOCHECK_SETTLE_LOOPS": "0"},
  "system": {"ticket": [], "free": []}
}
```

`system` may be a list (both modes) or an object with one list per mode. Every variant also gets the `system` files, `base_args` and `env` of the configuration file.

## Modes

- `ticket`: the prompt is the ticket as written, including the verification block.
- `free`: the verification heading and everything after it are cut off. The agent, or the harness, has to work out how to check the work. The tests are still in the repository.

## Configuration file

| Key | Meaning |
|---|---|
| `pi` | the pi binary |
| `provider`, `model` | passed to pi as `--provider` and `--model` |
| `agent_dir` | pi's agent directory (`PI_CODING_AGENT_DIR`), where `models.json` lives |
| `system` | system-prompt files appended for every variant |
| `base_args` | pi arguments for every variant; the example loads the tool-call cap |
| `env` | environment variables for every variant, for example `BENCH_TOOL_CAP` |
| `metrics_url` | optional vLLM `/metrics` URL. The runner then waits until no request is running before each run and records server-side token counters. |
| `ready_cmd` | optional shell command; exit code 0 means the server is ready. Checked before each run, for up to `ready_wait_s` seconds (3 600). |
| `tasks_dir`, `runs_dir` | where the tasks are and where working copies and event logs go |
| `variants_file` | optional, another `variants.json` |

## Runner

```text
run.py [--config config.json] <variant>[,<variant>…] [--modes ticket,free] [--reps 2]
       [--suite short|long] [--tasks t01,L0] [--out results/x.jsonl] [--retry-infra]
```

What it guarantees:

- **One run at a time.** Variants alternate inside a task (all variants on task 1, then all on task 2), so every variant sees the same server conditions.
- **No run is killed and there is no timeout.** A cap on tool calls (70, `BENCH_TOOL_CAP`) ends runaway runs softly: further tool calls are refused and the agent is told to write its report.
- **Success is decided on a clean copy of the tests.** After the run the task's test directory is restored from the original and `verify.sh` runs. Editing tests cannot produce a pass; whether tests were changed is recorded.
- **Server outages are flagged, not counted.** A run whose event log shows a connection error, a request the server aborted or an engine error gets `infra: true`. `--retry-infra` repeats such runs and keeps the outage rows in the file.
- **It resumes.** A (variant, mode, task, repetition) combination that already has a row is skipped.
- **It stops politely.** Create a file named `STOP` next to the output file; the runner ends after the current run.

Each run leaves `runs/<variant>/<mode>/<task>/r<rep>/` with the working copy (`repo/`), pi's event stream (`events.jsonl`), its stderr (`err.txt`) and the verification output (`verify.txt`).

## Result rows

One JSON object per line.

| Field | Meaning |
|---|---|
| `variant`, `mode`, `suite`, `task`, `rep` | what was run |
| `ok` | `verify.sh` passed |
| `rc` | exit code of pi |
| `wall_s` | seconds from start to exit of the agent process, the harness's own check runs included |
| `turns` | assistant messages, that is, model requests |
| `tok_in`, `tok_out` | tokens as reported by the provider, summed over turns; `tok_out` includes thinking |
| `tools`, `toolnames` | tool calls, total and per tool |
| `substituted` | HarnessMM: steps executed without a model turn |
| `length_stops` | turns that ended at the output limit |
| `infra` | the run hit a server outage and does not count |
| `autocheck` | which autocheck messages appeared and how often: `pass`, `fail`, `settle`, `length`, `nocheck` |
| `tests_changed` | the agent modified a test file |
| `srv_req`, `srv_ptok`, `srv_gtok`, `srv_cached` | server-side counters over the run (only with `metrics_url`) |
| `ts` | local time at the end of the run |
| `note`, `hung_s` | hand-added remarks on single rows; `hung_s` seconds are subtracted from `wall_s` by the analysis |

## Analysis

| Script | Output |
|---|---|
| `analyze.py <files> --variants a,b,c [--baseline a] [--mode …] [--suite …] [--tasks …] [--exclude-infra]` | a Markdown table for one slice: pass rate, turns (mean, median, p90, max), tokens, wall time, and the change against the baseline |
| `make_tables.sh` | `results/TABLES.md`: every slice of the final benchmark, the re-measurement and the exploration phase |
| `summary.py --json results/summary.json > results/SUMMARY.md` | the compact tables used in the study and the JSON the charts read |
| `charts.py [--labels file.json] [--css-vars] [--out dir]` | the two SVG figures, without any plotting library |
| `claims.py > results/CLAIMS.md` | every count the study quotes in prose, recomputed from the raw files |
| `../docs/build_study.py` | assembles `STUDY.md` from `docs/study_parts/` and the generated tables |

**Statistics.** For each variant and task the runs are averaged. The change against the baseline is the ratio of the sums of those per-task means, minus one, so every task weighs the same however many repetitions it has. The 95 % interval is a percentile bootstrap over tasks (4 000 resamples): tasks, not runs, are the unit that generalises. An interval that includes zero means the direction is not established.

## Reproducing the study

```bash
python3 run.py base,pack,autocheck,terminal,hmm --reps 2 --suite short --out results/final_A.jsonl
python3 run.py base,autocheck,terminal,hmm --reps 2 --suite long --out results/final_A.jsonl
# if any run was flagged as a server outage: repeat the two commands above with --retry-infra
bash make_tables.sh
python3 summary.py --json results/summary.json > results/SUMMARY.md
python3 charts.py
python3 claims.py > results/CLAIMS.md
python3 ../docs/build_study.py
```

The result files in `results/` are the ones the study was written from. `final_A.jsonl` and `final_B.jsonl` are the final benchmark, `next_B.jsonl` the re-measurement of version 0.1.1, `phase1_*.jsonl` the exploration phase.

## Practical notes

- Use a server with a prefix cache. Without one, every turn re-processes the whole conversation and the wall times mean something else.
- Do not share the server with other work while measuring. If you must, alternate variants (the runner does) and expect wider intervals.
- Run pi non-interactively with its standard input closed; the runner does this. A pi process started by hand with `-p` waits on an open terminal.
- Single runs vary a lot: the same task took our baseline between 5 and 18 turns. Two repetitions of the short suite are the minimum worth reading.
