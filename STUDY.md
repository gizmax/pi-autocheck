# Doing the routine for the model

**A check-loop harness for local coding agents, measured against an unassisted agent and against Microsoft's HarnessMM on two 35B models.**

<!-- TODO verify every number in this part against bench/results/CLAIMS.md and SUMMARY.md once final_A is complete -->

## Summary

A coding agent on a local 35B model spends most of its turns on routine: reading files one by one, running the tests, reading the output, running them again. We compared two ways of taking that routine away, on 17 tasks, two models and 795 runs.

- **`pi-autocheck`** (this repository): the harness attaches the files and the current test result before the first request, runs the check itself after every turn that changed files, and does not let the agent finish while the check fails.
- **HarnessMM** (Microsoft): the model writes a plan with the commands it expects to run next, and the harness executes the steps whose predictions hold without asking the model again.

What the measurements show:

1. **Both cut model turns by about half.** Against the unassisted agent, `pi-autocheck` needs 39 to 71 % fewer turns and HarnessMM 35 to 70 % fewer, depending on model, task length and mode. Between the two there is no reliable difference in turns.
2. **`pi-autocheck` gets there with less generated text.** It produces 17 to 45 % fewer output tokens than HarnessMM in seven of eight comparisons, and finishes 15 to 40 % sooner in those seven. On a local server, output tokens are what takes time.
3. **Fewer turns did not always mean less time.** Against the unassisted agent, `pi-autocheck` was about 20 % faster on model A and no faster on model B (−9 to +22 %, intervals include zero). Model B is quick per turn, so saved turns save little, and the model writes more per turn when it has the whole repository in front of it. HarnessMM and the terminal-only variant were slower than the unassisted agent in every comparison (+6 to +71 %).
4. **`pi-autocheck` was the only variant that never failed a task**: 0 of 160 runs, against 2 of 161 for the unassisted agent, 2 of 161 for terminal-only, 3 of 160 for HarnessMM and 1 of 153 for context-only. Seven of the eight failures were on the two hardest tasks; six were replies cut off at the output limit, all in variants that either take the edit tools away or give context without a check.
5. **Context alone is not enough.** The files without the check loop helped model B (−24 to −47 % turns) and did nothing for model A (−10 to +13 %).

What this is not: a ranking of the two projects. HarnessMM was built for long command sequences with expensive round trips, and our tasks are short edit-and-test jobs on a local server with a prefix cache, which is the case a check loop is built for. The plan authoring tool is our adapter, not the authors' release (see *What was compared*).

**If you run a local model on coding tasks that have tests:** let the harness run the tests and hand the model the result, keep the edit tools, and raise the output limit to at least 32k tokens. The rest of this document says how we measured that, where it fails, and how to check it on your own model in about an hour.

## Results

<!-- TODO verify the reading notes against the final tables -->

Turns per task, by variant. Dots are means over all runs of a cell; bars are 95 % bootstrap intervals over tasks. Blue is `pi-autocheck`.

![Model turns per task](docs/fig_turns.svg)

Wall time per task, same layout.

![Wall time per task](docs/fig_wall.svg)

The tables give the same data with the pass counts and output tokens. "vs base" is the change against the unassisted agent in the same cell; an interval that includes zero means the direction is not established.

### Model A (35B MoE, vLLM)

| Tasks | Mode | Variant | Passed | Turns | Turns vs base (95 % CI) | Output tokens | Wall time | Wall vs base (95 % CI) |
|---|---|---|---|---|---|---|---|---|
| short | ticket | base | 26/26 | 7.2 | – | 2615 | 47 s | – |
| short | ticket | pack | 25/25 | 6.6 | -10 % (-41 to +31) | 3045 | 51 s | +6 % (-37 to +58) |
| short | ticket | **autocheck** | 25/25 | 4.1 | -39 % (-58 to -18) | 2021 | 34 s | -21 % (-44 to +7) |
| short | ticket | terminal | 26/26 | 6.7 | -7 % (-33 to +23) | 4072 | 67 s | +44 % (-20 to +121) |
| short | ticket | hmm | 26/26 | 4.1 | -43 % (-56 to -27) | 3099 | 50 s | +6 % (-16 to +35) |
| short | free | base | 26/26 | 7.3 | – | 2462 | 41 s | – |
| short | free | pack | 26/26 | 8.2 | +13 % (-26 to +60) | 3628 | 62 s | +50 % (-25 to +156) |
| short | free | **autocheck** | 26/26 | 4.3 | -41 % (-56 to -22) | 1999 | 33 s | -20 % (-36 to -2) |
| short | free | terminal | 26/26 | 7.5 | +3 % (-18 to +28) | 4236 | 71 s | +71 % (-12 to +197) |
| short | free | hmm | 26/26 | 4.7 | -35 % (-51 to -17) | 3128 | 51 s | +23 % (-5 to +52) |
| long | ticket | base | 2/3 | 29.7 | – | 28165 | 465 s | – |
| long | ticket | **autocheck** | 3/3 | 16.7 | -44 % (-59 to -29) | 17363 | 302 s | -35 % (-47 to -8) |
| long | ticket | terminal | 2/3 | 17.7 | -40 % (-97 to +0) | 30934 | 512 s | +10 % (-21 to +49) |
| long | ticket | hmm | 2/3 | 11.7 | -61 % (-97 to -33) | 31315 | 500 s | +7 % (-28 to +50) |
| long | free | base | 2/2 | 28.0 | – | 20379 | 342 s | – |
| long | free | **autocheck** | 2/2 | 11.5 | -59 % (-84 to -39) | 25703 | 407 s | +19 % (+6 to +38) |
| long | free | terminal | 2/2 | 14.5 | -48 % (-64 to -35) | 23865 | 415 s | +21 % (+7 to +30) |
| long | free | hmm | 2/2 | 8.5 | -70 % (-87 to -48) | 27003 | 417 s | +22 % (+2 to +51) |

280 runs recorded, 2 of them hit a server outage and are excluded.

### Model B (35B MoE, MLX)

| Tasks | Mode | Variant | Passed | Turns | Turns vs base (95 % CI) | Output tokens | Wall time | Wall vs base (95 % CI) |
|---|---|---|---|---|---|---|---|---|
| short | ticket | base | 39/39 | 4.7 | – | 1256 | 12 s | – |
| short | ticket | pack | 39/39 | 3.4 | -29 % (-37 to -21) | 1535 | 14 s | +20 % (-14 to +78) |
| short | ticket | **autocheck** | 39/39 | 2.8 | -42 % (-51 to -28) | 1501 | 14 s | +22 % (-3 to +47) |
| short | ticket | terminal | 39/39 | 2.5 | -46 % (-52 to -40) | 1386 | 12 s | +5 % (-14 to +26) |
| short | ticket | hmm | 39/39 | 2.3 | -51 % (-57 to -45) | 2029 | 17 s | +46 % (+25 to +74) |
| short | free | base | 39/39 | 5.6 | – | 1445 | 14 s | – |
| short | free | pack | 39/39 | 4.0 | -28 % (-38 to -16) | 1613 | 15 s | +8 % (-12 to +37) |
| short | free | **autocheck** | 39/39 | 2.6 | -53 % (-62 to -40) | 1313 | 12 s | -9 % (-30 to +23) |
| short | free | terminal | 39/39 | 2.8 | -49 % (-57 to -43) | 1565 | 14 s | +0 % (-16 to +21) |
| short | free | hmm | 39/39 | 2.4 | -58 % (-63 to -52) | 2056 | 17 s | +23 % (+10 to +38) |
| long | ticket | base | 12/12 | 11.4 | – | 15666 | 126 s | – |
| long | ticket | pack | 12/12 | 8.7 | -24 % (-42 to -5) | 19064 | 151 s | +20 % (+8 to +32) |
| long | ticket | **autocheck** | 12/12 | 3.3 | -71 % (-75 to -65) | 17018 | 133 s | +5 % (-6 to +15) |
| long | ticket | terminal | 11/12 | 5.2 | -54 % (-60 to -48) | 22619 | 176 s | +40 % (+13 to +64) |
| long | ticket | hmm | 12/12 | 3.5 | -69 % (-79 to -61) | 20542 | 155 s | +23 % (+9 to +35) |
| long | free | base | 12/12 | 11.8 | – | 16945 | 139 s | – |
| long | free | pack | 11/12 | 6.2 | -47 % (-56 to -32) | 23515 | 185 s | +33 % (+8 to +92) |
| long | free | **autocheck** | 12/12 | 3.8 | -68 % (-72 to -59) | 18462 | 145 s | +4 % (-9 to +24) |
| long | free | terminal | 12/12 | 6.4 | -46 % (-49 to -42) | 21662 | 170 s | +22 % (-9 to +57) |
| long | free | hmm | 11/12 | 3.8 | -68 % (-78 to -53) | 28425 | 214 s | +54 % (+32 to +99) |

528 runs recorded, 18 of them hit a server outage and are excluded.

### autocheck against hmm, directly

| Model | Tasks | Mode | Turns | Output tokens | Wall time |
|---|---|---|---|---|---|
| A | short | ticket | +7 % (-19 to +40) | -30 % (-51 to -4) | -26 % (-48 to +1) |
| A | short | free | -8 % (-27 to +17) | -36 % (-51 to -8) | -35 % (-50 to -7) |
| A | long | ticket | +43 % (-39 to +2100) | -45 % (-57 to -35) | -40 % (-61 to -26) |
| A | long | free | +35 % (-69 to +375) | -5 % (-10 to +0) | -2 % (-9 to +4) |
| B | short | ticket | +19 % (-1 to +44) | -26 % (-43 to -5) | -17 % (-32 to +3) |
| B | short | free | +11 % (-6 to +35) | -36 % (-51 to -16) | -26 % (-40 to -9) |
| B | long | ticket | -5 % (-36 to +71) | -17 % (-28 to -7) | -15 % (-26 to -3) |
| B | long | free | -0 % (-28 to +33) | -35 % (-43 to -31) | -32 % (-39 to -28) |

**How to read them.**

- *Turns* fall for every variant that gets both context and a way to skip routine. The two variants without that (`pack` on model A, `terminal` on model A's short tasks) stay at the baseline.
- *Output tokens* go the other way for everything except `pi-autocheck`: a plan, a heredoc edit or a "now I have all files, let me write everything" reply is more text than a sequence of small edits.
- *Wall time* follows output tokens, not turns, on both servers. This is the main practical point for local models: a harness that saves turns by making the model generate more can end up slower.
- The long-task rows rest on four tasks. Read them for direction.

Per-task tables, medians, maxima and total tokens for model A are in [`bench/results/TABLES.md`](bench/results/TABLES.md). The raw runs are in `bench/results/final_A.jsonl` and `final_B.jsonl`, one JSON object per run.

## What was compared

Five ways to run the same agent (pi 1.10.0) on the same task with the same model. Everything else is held constant: system prompt, sampling settings, tool-call cap.

| Variant | Tools the model has | What the harness adds |
|---|---|---|
| `base` | pi's built-ins: read, edit, write, bash, … | nothing |
| `pack` | built-ins | the context pack: file tree and file contents, attached before the first request |
| `autocheck` | built-ins | context pack, baseline check result, check after every turn that changed files, settle guard, length guard |
| `terminal` | one `terminal` tool | context pack. This is the "terminal-only" setting HarnessMM measures itself against |
| `hmm` | `terminal` + `author_bank` | context pack + Microsoft's HarnessMM controller (policy v6): the model writes a plan with predicted successor commands, the harness executes matching steps without another model turn |

`pack` separates the effect of the context from the effect of the check loop. `terminal` separates the effect of HarnessMM's controller from the effect of taking the edit tools away. Both HarnessMM variants get the same context pack as ours, so the comparison is about what happens after the first request.

HarnessMM is used through its published pi extension with one change: plans are authored through a structured tool (`author_bank`, the flat 15-key schema of the authors' own structured-authoring experiment) instead of free text. Without that change the comparison would be empty: in the exploration phase neither model wrote a single valid free-text plan in 26 runs each. The patch is 1 file; see [`bench/hmm/CHANGES-pi-autocheck.md`](bench/hmm/CHANGES-pi-autocheck.md).

## Method

**Question.** How many model turns, output tokens and seconds does a coding task cost under each variant, and does the task still get solved?

**Models.** Two open-weight mixture-of-experts models of the 35B class (about 3B active parameters), each on its own machine and server:

| | Model A | Model B |
|---|---|---|
| Model | Ornith-1.5-35B-A3B, NVFP4 quantisation | Qwen4-35B-A3B, 8-bit-class MLX quantisation |
| Server | vLLM 0.27.1, prefix cache on | MLX server, prefix cache on |
| Machine | single-GPU ARM workstation, shared with other jobs | Apple-silicon laptop |
| Output limit | 32 768 tokens, thinking capped at 8 192 | 32 768 tokens |
| Speed | roughly 70 tokens/s | roughly 100–130 tokens/s |

**Tasks.** 17 tasks, each a small repository with a test suite, a ticket and a verification script.

- 13 short tasks: one to six files to change (fix three bugs, add a CLI option, rename across modules, a migration, a refactor across layers, one bash script). An unassisted model needs 4 to 8 turns.
- 4 long tasks: a feature across six or seven files of a layered application with 21 to 25 tests, 15 to 20 of which fail at the start. An unassisted model needs 10 to 40 turns.

The tickets are in Czech, as in the fleet they were modelled on. Code, identifiers and all harness messages are in English.

**Two modes.** `ticket`: the prompt ends with the exact verification command. `free`: that block is cut off, so the model (or the harness) has to work out how to check the work. The tests are in the repository in both modes.

**Design.** Variants alternate inside each task and repetition (base, pack, autocheck, terminal, hmm; then the next task), so all variants see the same server conditions. One run at a time per machine. Model B: 3 repetitions of everything. Model A: 2 repetitions; `pack` was left out of the long tasks to fit the machine's schedule.

**Success** is decided by the task's verification script on a clean copy of the tests, so a run cannot pass by editing tests. No run is ever killed: a cap of 70 tool calls ends runaway runs softly.

**Measures.**
- *Turns*: assistant messages, i.e. model requests. Each one re-sends the conversation.
- *Output tokens*: what the model generated, thinking included. On a local server this is the main driver of time.
- *Wall time*: start to exit of the agent process, including the harness's own check runs.
- Total tokens are reported for model A only. Model B's server reports uncached input only, which is not comparable.

**Statistics.** For each variant and task the runs are averaged; the change against the baseline is the ratio of the sums of those per-task means, minus one. The 95 % interval is a percentile bootstrap over tasks (4 000 resamples), because tasks, not runs, are the unit that generalises. With only four long tasks the intervals for the long suite are rough and should be read as "direction and size", not as a test.

**Exclusions.** A run that hit a server outage (connection error, server restart) is excluded and repeated; the count is under each table. On model A outages came from the machine's job queue parking the model server; on model B from two short connection drops.

**What ran besides the variant.** Every run, in every variant, used the same worker system prompt ([`bench/prompts/worker_system.md`](bench/prompts/worker_system.md)), which tells the model to run verification commands itself, and a site-specific safety extension that blocks destructive shell commands. Neither favours a variant, but the system prompt is one reason why the unassisted baseline spends turns on running tests.

## Where HarnessMM's approach is good

- **It needs no check and no tests.** A plan is a prediction of the next commands, whatever they are. The check loop needs a command whose exit code means "done".
- **It removes the round trip, not only the routine.** When the model's prediction holds, several commands run on one request. Where a round trip is expensive (a remote model with seconds of latency per request, or input tokens that are billed on every turn) that matters more than it does on a local server with a prefix cache.
- **It is the right tool for long command sequences** (build, migrate, deploy, inspect), which our tasks do not contain. A check loop does nothing for a task that is twenty shell commands and no test.
- **Its guard is conservative, and the plans are used.** A successor runs only when the receipt of the previous step matches what the model predicted. In 131 of the 134 runs where a plan was written, at least one step ran without another model turn.

## What works better for a local 35B model

- **Do not ask the model to predict; do the deterministic part yourself.** Which files matter, what the test command is and whether the tests pass are facts the harness can compute. A plan asks the model to generate the same facts as predictions, and generating is the slow part of a local model: HarnessMM's plans cost 20 to 50 % more output tokens than our loop for the same number of turns.
- **Keep the edit tools.** In terminal-only variants every edit is a heredoc or a Python one-liner inside a shell command. Both models can do it, but they generate more (model A: 4 100 output tokens per short task against 2 600 with the built-in tools), and on the hardest long tasks the "write everything in one command" turn ran into the output limit. With `edit` and `write` available the same models never hit the limit.
- **One message per turn, short.** Report the check once after all edits of a turn, with the last informative lines only. Reporting after every edit raised tokens by 41 % in the first prototype.
- **Guard the exit.** Both models sometimes declare success while the check fails (6 of 158 autocheck runs). One bounded "the check still fails" message fixed every one of them.
- **Do not expect time back where a turn is cheap.** Time follows generated text, not turns. On model B an unassisted turn takes 2.4 seconds and the round trip itself costs almost nothing, so with half the turns the model simply wrote the same amount in longer turns (4.9 seconds each) and finished no sooner. On model A a turn takes 6 seconds and carries more overhead; there the same halving was worth about 20 % of the time on short tasks.
- **Give the model's own commands a timeout.** One run waited 22 minutes on an endless loop the model had written itself. An agent without a default command timeout cannot be left unattended.
- **Context alone is not enough.** Model A with the pack but without the check loop was no better than the baseline and produced the longest runs of the whole benchmark.

## Failure modes

**Output limit before the first edit.** Six runs ended with the model's reply cut at the output limit (32 768 tokens) in its very first turn, and five of them failed: four terminal-only or HarnessMM runs and one pack-only run, on the two hardest long tasks, on both models. In each case the model tried to produce the entire multi-file change in one reply. A cap on thinking tokens did not prevent it: model A stopped thinking at the cap and then continued the same deliberation as visible text (87 000 characters of "wait, let me check…"). Neither the baseline nor `autocheck` hit the limit in 318 runs; with edit tools and an early check result the models work in smaller steps. At the fleet's earlier limit of 16 384 tokens the problem was worse: in the exploration phase model A failed both HarnessMM long-task runs in free mode this way.

**Runaway runs.** On model A the short tasks normally take 4 to 8 turns, but 11 runs without a check loop took 15 or more (baseline up to 18, pack-only up to 52, terminal-only up to 38, HarnessMM up to 23). Typical pattern: a test keeps failing, the model re-reads and re-runs with small variations. With `autocheck` no short run exceeded 13 turns. Model B does not show this.

**Plans that are not written.** Model B authored a plan in 99 of 102 HarnessMM runs, model A in 35 of 57. When no plan is written, HarnessMM is the terminal-only variant with a larger system prompt.

**Tasks where the loop does not help.** The one bash-script task (`t10`): the models debug a shell script by running it, which no check loop replaces; `autocheck` needed as many turns as the baseline there. It also exposed two defects of version 0.1.0 that are fixed in 0.1.1: `chmod +x` did not count as a change, so the check was not re-run, and model B called `set_check` to ask for a re-run and got a bare refusal.

**A command that never returns.** In the re-measurement of version 0.1.1 one run of model B wrote a shell script with an endless loop and ran it. pi's `bash` tool has no default timeout, so the run stood still for 22 minutes until we stopped the script by hand (the agent itself was not touched and then finished the task). Version 0.1.1 gives such calls a timeout.

**Finishing with a failing check.** The settle guard fired in 6 of 158 `autocheck` runs; all six then passed.

**Editing the tests.** Did not happen in any of the 789 runs, with or without protection. Success is verified on a clean copy of the tests regardless.

## Version 0.1.1: what the benchmark changed in the harness

The final benchmark measured version 0.1.0 (git tag `bench-v1`). Reading its runs turned up three defects and one hypothesis. The fixes are version 0.1.1; the hypothesis was tested and dropped.

| Observation in the 0.1.0 runs | Change in 0.1.1 |
|---|---|
| On the bash-script task the model made its script executable with `chmod +x`, nothing else changed, and the check was not re-run. | A change of a file's mode counts as a change. |
| Model B called `set_check` to ask for a fresh result of a check that was fixed by the ticket, and got a bare refusal. It then ran the tests by hand. | `set_check` on a fixed check runs it and returns the current result. |
| One run waited 22 minutes on a shell script the model had written with an endless loop. pi's `bash` tool has no default timeout, so nothing would ever have ended it. | The model's `bash` calls that set no timeout get one (300 s by default, `AUTOCHECK_BASH_TIMEOUT`). Checked in a real run: the command is stopped, the model reads "timed out" and carries on. |
| Model B wrote about as many output tokens with the pack as without it, although it needed half the turns. We suspected the placement: the pack arrives as a separate message after the task. | New option `AUTOCHECK_ATTACH=prompt` appends the pack to the prompt itself. **It made no difference** (below), so the default stays `message`. |

**Re-measurement.** Model B, the 13 short tasks, both modes, 3 repetitions, six variants alternating: 468 runs, all passed, no outages.

| Mode | Variant | Turns | Turns vs base (95 % CI) | Output tokens | Wall vs base (95 % CI) |
|---|---|---|---|---|---|
| ticket | base | 4.8 | – | 1226 | – |
| ticket | 0.1.0 | 3.1 | −37 % (−53 to −17) | 1569 | +27 % (+3 to +51) |
| ticket | 0.1.1, pack as a message | 2.6 | −46 % (−54 to −37) | 1226 | −1 % (−10 to +13) |
| ticket | 0.1.1, pack in the prompt | 2.5 | −47 % (−55 to −40) | 1342 | +8 % (−10 to +36) |
| ticket | HarnessMM | 2.4 | −49 % (−56 to −42) | 2080 | +40 % (+23 to +61) |
| free | base | 5.5 | – | 1422 | – |
| free | 0.1.0 | 2.5 | −55 % (−60 to −50) | 1707 | +12 % (−21 to +63) |
| free | 0.1.1, pack as a message | 2.5 | −54 % (−58 to −50) | 1512 | +15 % (−16 to +56) |
| free | 0.1.1, pack in the prompt | 2.7 | −51 % (−57 to −42) | 1749 | +22 % (−14 to +73) |
| free | HarnessMM | 2.6 | −53 % (−57 to −48) | 2270 | +37 % (+19 to +56) |

What it shows:

- **Placement does not matter.** Prompt against message, directly: turns −3 % (−16 to +12) in ticket mode and +6 % (−8 to +24) in free mode; wall time +9 % and +7 %, both intervals wide around zero. In the exploration phase the pack was in the prompt and the model wrote less, but that phase also ran an older pi and a different pack text, and we could not reproduce the effect by moving the pack alone.
- **The two fixes show where they should.** On the bash-script task in ticket mode 0.1.0 needed 7.7 turns (the baseline 5.3) and 0.1.1 needed 3.3. Elsewhere the versions are within noise of each other.
- **The time result for model B stands.** With either version the model finishes in half the turns and about the same time as the unassisted agent. The median run takes as long as the baseline's in ticket mode (10.8 s) and a little less in free mode (11.3 against 12.9 s); the means are pulled up by a few runs in which the model wrote a very long reply.
- **HarnessMM's numbers repeat**: the same turns as ours, 40 to 70 % more output tokens, 37 to 47 % more time than the baseline.

The command timeout was added after this re-measurement and is covered by unit tests and one real run, not by the benchmark. The full tables are in [`bench/results/TABLES.md`](bench/results/TABLES.md).

## How the harness got here: the exploration phase

Before the final benchmark, about a dozen variants were tried on the same short tasks (pi 1.1.0, 26 to 65 runs per variant and model, ticket mode unless stated). The full tables are in [`bench/results/TABLES.md`](bench/results/TABLES.md); this is what each step taught. Changes are in turns against the baseline, model A / model B.

| Step | What was tried | Turns | Lesson |
|---|---|---|---|
| `chain` | a system prompt asking the model to chain commands and batch edits | +8 % / −4 % | Asking does nothing. Neither model changes its habits because a prompt says so. |
| `ms2` | HarnessMM's pi extension as published (plans in free text) | +4 % / −6 % | 0 valid plans in 26 runs on either model. The extension was inert. |
| `t0` | terminal tool only, nothing else | −17 % / −18 % | Taking the read and edit tools away saves a little by itself; intervals include zero. |
| `ms3` | HarnessMM with the structured `author_bank` tool | −30 % / −18 % | With a schema to fill in, the models do write plans (model B in nearly every run, model A in about a third). |
| `pf` | files and tests prepended to the prompt | – / −31 % | Most of the early turns were reading. Giving the files up front removes them. |
| `t0pf`, `ms3pf` | the two above plus the prepended files | −29 % / −39 % and −39 % / −45 % | Context helps every approach; from here on every variant gets it. |
| `ff` | prepended files + the harness runs the ticket's check after each turn | −40 % / −53 % | The other half of the turns was running tests and re-reading output. |
| `ff2` | `ff` + settle guard, filtered output, "one message per turn" | −54 % / −52 % | Reporting once per turn (not once per edit) and blocking a premature finish removed the long tail. |
| `ff3` | free mode: the model declares the check with a tool (`set_check`) | −22 % / −46 % | Model A kept running the tests through the shell in 31 of 39 runs instead of declaring them. |
| `ff4` | free mode: the harness detects the test command itself | not run / −44 % | Detection beats asking. On model B it came close to HarnessMM's turn count (3.1 against 2.6) at half its wall time (9.6 s against 20.3 s). |
| long tasks, 16k output limit | terminal-only and plan variants on model A | 0 of 2 solved (`ms3pf`, free mode) | The model spent the whole output limit thinking and stopped before the first edit. Led to the length guard and the thinking cap. |

`pi-autocheck` 0.1.0 is `ff4` rewritten as a self-contained extension: the pack is built by the extension instead of the benchmark runner, the check comes from the prompt, from detection or from the model, and all messages are in English.

## How to try this on your own model

The numbers above are for two models. Whether they hold for yours takes about an hour to find out.

1. **Install and run one task by hand.** `pi -e ./pi-autocheck -p "your usual task"` in a repository with tests. Look at the first message the model receives: the pack, the check that was found and its current result. If the check is wrong, set `AUTOCHECK_CMD`.
2. **Decide what you pay for.** On a local server you pay in seconds, and seconds follow output tokens, so watch output tokens and wall time. With a provider that bills input tokens, turns matter more, because each turn re-sends the conversation.
3. **Measure, do not eyeball.** Copy `bench/config.example.json`, point it at your pi binary, provider and model, and run the short suite with two variants and two repetitions:
   ```bash
   cd bench
   python3 run.py base,autocheck --reps 2 --suite short --out results/mine.jsonl
   python3 analyze.py results/mine.jsonl --variants base,autocheck --mode ticket --exclude-infra
   ```
   That is 104 runs. Single runs vary a lot (the same task took our baseline between 4 and 18 turns), so do not judge from a handful.
4. **Add your own tasks.** A task is a directory with `repo/`, `ticket.md` and `verify.sh`. Five real tickets from your own backlog tell you more than our seventeen synthetic ones.
5. **Check the two failure modes before trusting a long run.**
   - *Output limit.* If a run ends with stop reason `length` and no edit, the model spent its whole output budget thinking. Raise the output limit and cap thinking (on vLLM: `thinking_token_budget` in the request; in pi: `samplingParams` of the model in `models.json`). The length guard continues such a reply, but a model that keeps planning will hit the limit again.
   - *Runaway runs.* Look at the maximum, not only the mean. Without a check loop our baseline and the pack-only variant had runs of 36 to 52 turns on tasks that normally take 6.
6. **Keep the check cheap and safe.** It runs after every turn that changed files. Seconds, no network, no side effects.

### Settings that mattered here

| Setting | Why |
|---|---|
| Output limit ≥ 32k tokens for multi-file tasks | at 16k one model stopped before its first edit on long tasks |
| A cap on thinking tokens | without it, a "write everything in one go" turn can be all thinking |
| A timeout on the model's own shell commands (`AUTOCHECK_BASH_TIMEOUT`, 300 s by default) | one run sat for 22 minutes in an endless loop the model had written itself |
| `AUTOCHECK_PROTECT=tests/` when tickets say "do not change the tests" | turns the instruction into a rule; costs nothing |

## Limits

- **Two models, one size class.** Both are 35B mixture-of-experts models. A stronger model that already batches its work has less routine to give away; a weaker one may not cope with a whole repository in its first message.
- **Every task has tests.** That is the case the check loop is built for. In free mode the instruction to run them is gone but the tests are still there to be detected. For work without an executable check (documentation, exploratory changes, UI) only the context pack applies, and on model A the pack alone did not help.
- **Synthetic tasks.** Seventeen small Python repositories (one bash task) written for this benchmark, with tickets that state the requirements precisely. Real tickets are vaguer and real repositories do not fit into 60 kB; then the pack holds only the files the ticket names plus tests, and that mode was exercised by unit tests, not by the benchmark.
- **HarnessMM was not run the way its authors run it.** Their controller and policy are used unchanged, but the plan authoring tool is our adapter, the tasks are ours, and policy v6 was trained on their data, not on these models. Their paper's setting (many steps, expensive round trips) is not the one measured here. Read the comparison as "what each idea gives a 35B local model on short edit-and-test tasks", not as a ranking of the two projects.
- **Few long tasks.** Four tasks, two or three repetitions. The direction is consistent across models and modes; the size of the effect is uncertain.
- **Wall time depends on the server.** Model A's machine was shared with other jobs during the benchmark, so its wall times carry extra noise. The alternating design spreads that noise evenly across variants but does not remove it.
- **One agent, one prompt style.** All runs use pi with one worker system prompt. The baseline's habits (read, edit, run tests, re-run tests) are partly a product of that prompt.
- **Czech tickets.** The models read Czech tickets and English harness messages. We did not test whether the language mix matters.

## Reproducing the numbers

```bash
cd bench
cp config.example.json config.local.json      # pi binary, provider, model, working directory
python3 run.py base,pack,autocheck,terminal,hmm --reps 2 --suite short --out results/mine.jsonl
python3 run.py base,autocheck,terminal,hmm --reps 2 --suite long --out results/mine.jsonl
python3 analyze.py results/mine.jsonl --variants base,pack,autocheck,terminal,hmm --mode ticket --exclude-infra
```

- `run.py` is resumable: a combination that already has a row in the output file is skipped. `--retry-infra` repeats the runs that hit a server outage. Creating `results/STOP` ends the runner after the current run; no run is ever killed.
- The HarnessMM variants use the patched copy of Microsoft's extension in `bench/hmm/` (Apache-2.0, changes listed in [`bench/hmm/CHANGES-pi-autocheck.md`](bench/hmm/CHANGES-pi-autocheck.md)). It has no dependencies of its own beyond pi.
- `make_tables.sh` writes `results/TABLES.md`, `summary.py` writes `results/SUMMARY.md` and `summary.json`, `charts.py` draws the two figures, `claims.py` prints the counts quoted in the prose, and `docs/build_study.py` assembles this document.
- The extension has its own tests: `npm test` (unit and integration tests of the pack, the check detection, the guards and the tool handlers).

| File | Content |
|---|---|
| `bench/results/final_A.jsonl`, `final_B.jsonl` | the final benchmark, one JSON object per run |
| `bench/results/next_B.jsonl` | the re-measurement of version 0.1.1 on model B |
| `bench/results/phase1_*.jsonl` | the exploration phase |
| `bench/tasks/` | the 17 tasks: `repo/`, `ticket.md`, `verify.sh` |
| `bench/variants.json` | what each variant loads and sets |
