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
| Model | Ornith-1.5-35B-A3B, NVFP4 quantisation | Qwen4-35B-A3B (a community fine-tune), 8-bit-class MLX quantisation |
| Server | vLLM 0.27.1, prefix cache on | MLX server, prefix cache on |
| Machine | single-GPU ARM workstation, shared with other jobs | Apple-silicon laptop |
| Output limit | 32 768 tokens, thinking capped at 8 192 | 32 768 tokens |
| Speed | roughly 70 tokens/s | roughly 100–130 tokens/s |

**Tasks.** 17 tasks, each a small repository with a test suite, a ticket and a verification script.

- 13 short tasks: one to six files to change (fix three bugs, add a CLI option, rename across modules, a migration, a refactor across layers, one bash script). An unassisted model needs 4 to 8 turns.
- 4 long tasks: a feature across six or seven files of a layered application with 21 to 25 tests, 15 to 20 of which fail at the start. An unassisted model needs 7 to 19 turns on model B and 16 to 61 on model A.

The tickets are in Czech, as in the real tickets they were modelled on. Code, identifiers and all harness messages are in English.

**Two modes.** `ticket`: the prompt ends with the exact verification command. `free`: that block is cut off, so the model (or the harness) has to work out how to check the work. The tests are in the repository in both modes.

**Design.** Variants alternate inside each task and repetition (base, pack, autocheck, terminal, hmm; then the next task), so all variants see the same server conditions. One run at a time per machine. Model B: 3 repetitions of everything. Model A: 2 repetitions; `pack` was left out of the long tasks to fit the time available on its machine.

**Success** is decided by the task's verification script on a clean copy of the tests, so a run cannot pass by editing tests. No run is ever killed: a cap of 70 tool calls ends runaway runs softly.

**Measures.**
- *Turns*: assistant messages, i.e. model requests. Each one re-sends the conversation.
- *Output tokens*: what the model generated, thinking included. On a local server this is the main driver of time.
- *Wall time*: start to exit of the agent process, including the harness's own check runs.
- Total tokens are reported for model A only. Model B's server reports uncached input only, which is not comparable.

**Statistics.** For each variant and task the runs are averaged; the change against the baseline is the ratio of the sums of those per-task means, minus one. The 95 % interval is a percentile bootstrap over tasks (4 000 resamples), because tasks, not runs, are the unit that generalises. With only four long tasks the intervals for the long suite are rough and should be read as "direction and size", not as a test.

**Exclusions.** A run that hit a server outage is excluded and repeated; the count is under each table. An outage is recognised from the run's own event log: a connection error, a request the server aborted, or an engine error reported by the server. On model A outages came from the machine's job queue parking the model server for other work; on model B from two short connection drops. Three runs on model A were first recorded as failures of the model, because the runner recognised only connection errors. Reading the event logs showed the server had aborted the request (two runs) or reported an engine error (one run); the runner was corrected, the three rows are flagged in the result file with a note, and the runs were repeated like any other outage.

**What ran besides the variant.** Every run, in every variant, used the same worker system prompt ([`bench/prompts/worker_system.md`](bench/prompts/worker_system.md)), which tells the model to run verification commands itself, and a site-specific safety extension that blocks destructive shell commands. Neither favours a variant, but the system prompt is one reason why the unassisted baseline spends turns on running tests.
