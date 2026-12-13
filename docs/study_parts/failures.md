## Failure modes

**A reply cut at the output limit.** Eighteen runs had a reply cut at the limit of 32 768 tokens, and fourteen of them failed. In each case the model tried to produce the entire multi-file change, or a complete analysis of it, in one reply. A cap on thinking tokens did not prevent it: model A stopped thinking at the cap and then continued the same deliberation as visible text (87 000 characters of "wait, let me check…").

| Variant | Runs with a cut reply | Failed | Where |
|---|---|---|---|
| HarnessMM | 7 | 7 | long tasks, six on model A |
| terminal-only | 5 | 5 | long tasks, four on model A |
| context only | 2 | 1 | long tasks, model B |
| unassisted | 1 | 1 | hardest long task, model A |
| `pi-autocheck` | 3 | 0 | long tasks, model A |

The variants that take the edit tools away are hit most: all of the change has to fit into one shell command. They usually fail in the first one to four turns, before any file is changed. `pi-autocheck` is not immune to the cut, but it does not end there: the harness tells the model its reply was cut and to continue in smaller steps, and in all three runs the model then finished the task. At the fleet's earlier limit of 16 384 tokens the problem was worse: in the exploration phase model A failed both HarnessMM long-task runs in free mode this way.

**Running out of steps.** The other two failures of the unassisted agent were runs on the hardest long task that reached the cap of 70 tool calls with tests still failing (53 and 57 turns). `pi-autocheck` needed 18 to 36 turns for the same task and passed all four runs.

**Reporting work that did not happen.** One HarnessMM run on model A ended after a single turn: the model wrote that it had edited the files and that all tests passed, without having called a tool. Nothing in that variant checks the claim. This is the case the settle guard exists for.

**Runaway runs.** On model A the short tasks normally take 4 to 8 turns, but 11 runs without a check loop took 15 or more (baseline up to 18, pack-only up to 52, terminal-only up to 38, HarnessMM up to 23). Typical pattern: a test keeps failing, the model re-reads and re-runs with small variations. With `autocheck` one short run reached 15 turns and none went beyond. Model B does not show this.

**Plans that are not written.** Model B authored a plan in 99 of 102 HarnessMM runs, model A in 40 of 68. When no plan is written, HarnessMM is the terminal-only variant with a larger system prompt.

**Tasks where the loop does not help.** The one bash-script task (`t10`): the models debug a shell script by running it, which no check loop replaces; `autocheck` needed as many turns as the baseline there. It also exposed two defects of version 0.1.0 that are fixed in 0.1.1: `chmod +x` did not count as a change, so the check was not re-run, and model B called `set_check` to ask for a re-run and got a bare refusal.

**A command that never returns.** In the re-measurement of version 0.1.1 one run of model B wrote a shell script with an endless loop and ran it. pi's `bash` tool has no default timeout, so the run stood still for 22 minutes until we stopped the script by hand (the agent itself was not touched and then finished the task). Version 0.1.1 gives such calls a timeout.

**Finishing with a failing check.** The settle guard fired in 5 of 170 `autocheck` runs; all five then passed.

**Editing the tests.** Did not happen in any of the 834 runs, with or without protection. Success is verified on a clean copy of the tests regardless.
